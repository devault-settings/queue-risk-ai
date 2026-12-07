"""Recalibration: rescale the model's probabilities to a build rate known at decision time.

    python -m queue_risk.calibrate                  # validation: 2015-2018, gap-respecting fits
    python -m queue_risk.calibrate --posthoc-test   # also 2019-2020 (POST HOC; logged to reports/posthoc_log.md)

The LASSO ranks well across years, but its probabilities don't transfer: on the one-time test
it predicted about 2.3x the builds that happened. The deck's "Decide" rule (back early when
the top picks' hit rate beats the ~28% break-even) needs a probability forecast made AT ENTRY,
so we shift the model's log-odds by one constant so that the average prediction for the new
cohort equals a target rate a fund could know at that time. Rankings are unchanged.

Two targets for entry year t, both using only labels known by year t (same convention as the
test: cohort t-5's 5-year labels count as known in year t):
  latest-closed  the 5-year build rate of cohort t-5 (the reviewer's proposal)
  early-signal   the 2-year build rate of cohort t-2, times the 5-year / 2-year ratio pooled
                 over all closed cohorts (<= t-5). Designed AFTER seeing the per-cohort rates
                 in this repo, so treat its results as exploratory.

Reported for each year: actual build rate, target, and the recalibrated predicted vs. actual
MW-weighted hit rate of the top 25 (ranked by chance x MW), against the 28% break-even.
"""
import argparse

import numpy as np
import pandas as pd

from . import config, data, features, strategy
from .gapcheck import fit_score

K = 25


def shift_to_rate(p, target):
    """Add one constant to logit(p) so that mean(p') == target (bisection). Order-preserving."""
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    z = np.log(p / (1 - p))
    lo, hi = -20.0, 20.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if np.mean(1 / (1 + np.exp(-(z + mid)))) < target:
            lo = mid
        else:
            hi = mid
    return 1 / (1 + np.exp(-(z + (lo + hi) / 2)))


def cohort_rates(raw):
    """Count-based build rates by entry year, within 2 and within 5 years."""
    r = {}
    for h in (2, config.HORIZON):
        P = data.built_within(raw, h)
        r[h] = P.groupby("q_year")["built"].mean()
    return r


def targets(rates, t):
    r2, r5 = rates[2], rates[config.HORIZON]
    closed = [c for c in r5.index if c <= t - config.HORIZON and c >= config.FIRST_YEAR]
    ratio = r5[closed].mean() / r2[closed].mean()
    return {"latest-closed": float(r5[t - config.HORIZON]),
            "early-signal": float(r2[t - 2] * ratio)}


def year_rows(t, p, y, mw, rates):
    tg = targets(rates, t)
    s = p * mw
    top = np.argsort(-s, kind="stable")[:K]
    actual_top = (mw[top] * y[top]).sum() / mw[top].sum()
    row = {"year": t, "actual rate": y.mean(), "raw mean prediction": p.mean(),
           "actual top-25 MW built": actual_top,
           "raw predicted top-25": (mw[top] * p[top]).sum() / mw[top].sum()}
    for name, target in tg.items():
        q = shift_to_rate(p, target)
        row[f"target ({name})"] = target
        row[f"predicted top-25 ({name})"] = (mw[top] * q[top]).sum() / mw[top].sum()
    return row


def fmt(df):
    pct = df.copy()
    for c in pct.columns:
        if c != "year":
            pct[c] = (100 * pct[c]).round(1)
    return pct.set_index("year")


def decisions(df, BREAK_EVEN):
    lines = []
    for name in ("raw", "latest-closed", "early-signal"):
        col = "raw predicted top-25" if name == "raw" else f"predicted top-25 ({name})"
        said = df[col] >= BREAK_EVEN
        right = (said == (df["actual top-25 MW built"] >= BREAK_EVEN))
        lines.append(f"{name}: says back early in {list(df.loc[said, 'year'])}; "
                     f"right in {int(right.sum())} of {len(df)} years")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--posthoc-test", action="store_true",
                    help="also score 2019-2020 (post hoc, after the signed-off run; logged)")
    args = ap.parse_args()
    raw = data.load_raw_queue()
    rates = cohort_rates(raw)
    BREAK_EVEN = strategy.breakeven_median(raw)
    P = data.built_within(raw, config.HORIZON).reset_index(drop=True)
    last = 2020 if args.posthoc_test else 2018
    P = P[P["q_year"] <= last].reset_index(drop=True)
    X, y = features.build_features(raw, P)
    X, y = X.reset_index(drop=True), np.asarray(y)
    yrs, mw = P["q_year"].to_numpy(), P["mw_total"].fillna(0).to_numpy()

    print(f"Break-even hit rate (median across sourced assumptions): {BREAK_EVEN:.0%}\n")
    # Validation: for each 2015-2018 entry year, LASSO fit on cohorts <= t-5 (gap-respecting).
    rows = []
    for t in range(2015, 2019):
        fm, sm = yrs <= t - config.HORIZON, yrs == t
        p = fit_score("LASSO logistic", X, y, fm, sm)
        rows.append(year_rows(t, p, y[sm], mw[sm], rates))
    val = pd.DataFrame(rows)
    print("Validation 2015-2018 (LASSO fit on cohorts <= t-5), % :")
    print(fmt(val).T.to_string())
    for line in decisions(val, BREAK_EVEN):
        print("  " + line)

    if args.posthoc_test:
        # The frozen headline model, fit on 2005-2014 as in the signed-off run.
        fm = yrs <= 2014
        rows = []
        for t in (2019, 2020):
            sm = yrs == t
            p = fit_score("LASSO logistic", X, y, fm, sm)
            rows.append(year_rows(t, p, y[sm], mw[sm], rates))
        test = pd.DataFrame(rows)
        print("\nPOST HOC test 2019-2020 (frozen LASSO fit on 2005-2014), % :")
        print(fmt(test).T.to_string())
        dec = decisions(test, BREAK_EVEN)
        for line in dec:
            print("  " + line)
        _log(test, dec, BREAK_EVEN)


def _log(test, dec, be):
    import subprocess
    from datetime import datetime
    log = config.ROOT / "reports" / "posthoc_log.md"
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                                text=True, cwd=config.ROOT).stdout.strip()
    except OSError:
        commit = "unknown"
    t = fmt(test)
    lines = [f"\n## {datetime.now():%Y-%m-%d %H:%M} | commit {commit} | run: python -m queue_risk.calibrate --posthoc-test\n",
             "Recalibration (shift of the frozen LASSO's log-odds to a build rate known at entry), "
             "scored on the 2019-2020 test cohort AFTER the signed-off run. Does not change the reported results.\n"]
    for yr, r in t.iterrows():
        lines.append(f"- {yr}: actual build rate {r['actual rate']:.1f}%, raw mean prediction {r['raw mean prediction']:.1f}%; "
                     f"targets: latest-closed {r['target (latest-closed)']:.1f}%, early-signal {r['target (early-signal)']:.1f}%. "
                     f"Top 25 by chance x MW: actual {r['actual top-25 MW built']:.1f}% of MW built; predicted raw "
                     f"{r['raw predicted top-25']:.1f}%, latest-closed {r['predicted top-25 (latest-closed)']:.1f}%, "
                     f"early-signal {r['predicted top-25 (early-signal)']:.1f}%")
    lines.append(f"- Decision vs. the {be:.0%} break-even: " + "; ".join(dec))
    with log.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"logged to {log.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
