"""Validation that respects the 5-year gap: a sensitivity check, not a re-selection.

    python -m queue_risk.gapcheck            # prints everything, writes reports/gap_check.md

Why: the test leaves a 5-year gap between training and test cohorts (train 2005-2014,
test 2019-2020), because a 2014 entry's 5-year label is only known in 2019. The validation
behind most deck numbers did not: rolling CV fit on every entry before year t, and the
2015-2018 "out-of-time" scores came from one model fit on all of 2005-2014. A fund deciding
on 2015 entries could not have trained on 2011-2014 outcomes.

What this module does, at the FROZEN model settings (models.selected; nothing is re-tuned):
  A. rolling CV over 2010-2014: fit on cohorts <= t-1 (as reported) vs. <= t-5 (gap)
  B. 2015-2018 out of time: one fit on 2005-2014 (as reported) vs. for each entry year t,
     a fit on cohorts <= t-5 (gap). Pooled and per-year AUC, top-20% lift.
  C. the money slide (notebook 04's method): top 25 a year, waste per MW built, and the
     top 25's MW-weighted share built, next to each cohort's own MW-weighted build rate,
     ranked by chance x MW (what a fund backing capacity uses) and by chance alone.
The 2019-2020 test cohort is never loaded.
"""
import numpy as np
import pandas as pd

from . import config, data, evaluate, features, impact
from .models import selected
from .split import rolling_folds

GAP = config.HORIZON
OOT = range(2015, 2019)
K = 25
COST = config.DEV_COST_RANGE_USD[1]
MODELS = ["Historical rate (region x tech)", "Logistic regression", "LASSO logistic", "CART",
          "Random forest", "Gradient boosting"]
SHORT = {"Historical rate (region x tech)": "Rule of thumb (historical rate)",
         "LASSO logistic": "LASSO (headline)"}


def load():
    raw = data.load_raw_queue()
    P = data.built_within(raw, config.HORIZON)
    P = P[P["q_year"] <= OOT[-1]].reset_index(drop=True)       # test cohort dropped first
    X, y = features.build_features(raw, P)
    return P, X.reset_index(drop=True), np.asarray(y)


def fit_score(name, X, y, fit_mask, score_mask):
    est = selected(name, X[fit_mask])
    est.fit(X[fit_mask], y[fit_mask])
    return est.predict_proba(X[score_mask])[:, 1]


def rolling_cv(P, X, y, gap):
    tr = P["q_year"].between(*config.SPLITS["within"]["train"]).to_numpy()
    Xt, yt, yrs = X[tr].reset_index(drop=True), y[tr], P.loc[tr, "q_year"].reset_index(drop=True)
    out = {}
    for name in MODELS:
        per = {}
        for fit, val in rolling_folds(yrs, gap=gap):
            fm, vm = np.zeros(len(yt), bool), np.zeros(len(yt), bool)
            fm[fit], vm[val] = True, True
            per[int(yrs[val[0]])] = evaluate.roc_auc_score(yt[vm], fit_score(name, Xt, yt, fm, vm))
        out[name] = per
    return out


def out_of_time(P, X, y, name, gap):
    """Scores for every 2015-2018 project. gap=None: one fit on 2005-2014 (as reported)."""
    yrs = P["q_year"].to_numpy()
    p = np.full(len(P), np.nan)
    if gap is None:
        fm, sm = (yrs <= 2014), np.isin(yrs, list(OOT))
        p[sm] = fit_score(name, X, y, fm, sm)
    else:
        for t in OOT:
            fm, sm = (yrs <= t - gap), (yrs == t)
            p[sm] = fit_score(name, X, y, fm, sm)
    return p


def lift_top20(yy, pp):
    k = round(len(pp) * 0.2)
    top = np.argsort(-pp, kind="stable")[:k]
    return yy[top].mean(), yy.mean()


def money(P, y, s_rule, s_model):
    """Notebook 04's money-slide numbers, ranked by chance x MW and by chance alone."""
    yrs, mw = P["q_year"].to_numpy(), P["mw_total"].fillna(0).to_numpy()
    tot = {"Random picks": [0.0, 0.0], "Rule of thumb": [0.0, 0.0], "Our model": [0.0, 0.0]}
    rows = []
    for t in OOT:
        i = yrs == t
        yy, m = y[i], mw[i]
        tot["Random picks"][0] += COST * K * (1 - yy.mean())
        tot["Random picks"][1] += K * (m * yy).mean()
        for nm, s in [("Rule of thumb", s_rule[i] * m), ("Our model", s_model[i] * m)]:
            r = impact.portfolio(yy, m, s, K, COST)
            tot[nm][0] += r["wasted_usd"]
            tot[nm][1] += r["mw_built"]
        share = lambda idx: 100 * (m[idx] * yy[idx]).sum() / m[idx].sum()
        rows.append({"year": t,
                     "top 25 by chance x MW: MW built %": share(impact.backed(s_model[i] * m, K)),
                     "top 25 by chance alone: MW built %": share(impact.backed(s_model[i], K)),
                     "cohort average: MW built %": 100 * (m * yy).sum() / m.sum(),
                     "cohort average: projects built %": 100 * yy.mean()})
    waste = {k: w / b / 1e3 for k, (w, b) in tot.items()}
    return waste, pd.DataFrame(rows).set_index("year")


def _md_table(df: pd.DataFrame) -> str:
    head = "| " + " | ".join([df.index.name or ""] + list(df.columns)) + " |"
    rows = ["| " + " | ".join([str(i)] + [f"{v:g}" for v in r]) + " |" for i, r in zip(df.index, df.to_numpy())]
    return "\n".join([head, "|" + "---|" * (len(df.columns) + 1)] + rows)


def main():
    P, X, y = load()
    yrs = P["q_year"].to_numpy()
    oot = np.isin(yrs, list(OOT))
    md = ["# Validation with the 5-year gap (sensitivity check)", "",
          "Generated by `python -m queue_risk.gapcheck`. Frozen model settings; nothing re-selected; "
          "the 2019-2020 test cohort is not loaded. *As reported* = the original protocol "
          "(fit on every earlier cohort). *Gap* = fit only on cohorts at least 5 years older than "
          "the scored year, as in the test.", ""]

    # ---- A. rolling CV
    print("A. Rolling CV, frozen settings: mean AUC over validation years 2010-2014")
    md += ["## A. Rolling CV (validation years 2010-2014, frozen settings)", "",
           "| Model | As reported (fit <= t-1) | Gap (fit <= t-5) | Gap, by year |", "|---|---|---|---|"]
    cv1, cv5 = rolling_cv(P, X, y, 1), rolling_cv(P, X, y, GAP)
    for name in MODELS:
        a, b = np.mean(list(cv1[name].values())), np.mean(list(cv5[name].values()))
        by = ", ".join(f"{t}: {v:.3f}" for t, v in cv5[name].items())
        print(f"  {name:34s} as reported {a:.3f} | gap {b:.3f}   ({by})")
        md.append(f"| {SHORT.get(name, name)} | {a:.3f} | {b:.3f} | {by} |")

    # ---- B. 2015-2018 out of time
    print("\nB. 2015-2018 out of time (3,484 projects)")
    md += ["", "## B. 2015-2018 out of time", "",
           "| Model | AUC as reported | AUC with gap [95% CI] | Gap AUC by year (2015 / 16 / 17 / 18) | Top 20% built, as reported | Top 20% built, gap |",
           "|---|---|---|---|---|---|"]
    S = {}
    for name in MODELS:
        p0, p5 = out_of_time(P, X, y, name, None), out_of_time(P, X, y, name, GAP)
        S[name] = (p0, p5)
        yy = y[oot]
        a0, a5 = evaluate.roc_auc_score(yy, p0[oot]), evaluate.roc_auc_score(yy, p5[oot])
        lo, hi = evaluate.bootstrap_ci(yy, p5[oot], evaluate.roc_auc_score, n=1000, seed=config.SEED)
        per = " / ".join(f"{evaluate.roc_auc_score(y[yrs == t], p5[yrs == t]):.3f}" for t in OOT)
        (t0, base), (t5, _) = lift_top20(yy, p0[oot]), lift_top20(yy, p5[oot])
        print(f"  {name:34s} AUC {a0:.3f} -> gap {a5:.3f} [{lo:.3f}, {hi:.3f}]  by year {per}  "
              f"top20% {100*t0:.1f}% ({t0/base:.2f}x) -> {100*t5:.1f}% ({t5/base:.2f}x), avg {100*base:.1f}%")
        md.append(f"| {SHORT.get(name, name)} | {a0:.3f} | **{a5:.3f}** [{lo:.3f}, {hi:.3f}] | {per} | "
                  f"{100*t0:.1f}% ({t0/base:.2f}x) | {100*t5:.1f}% ({t5/base:.2f}x) |")
    md.append(f"\nAverage built within 5 years, 2015-2018: {100*y[oot].mean():.1f}% of projects. "
              "Top 20% = the 20% of all 2015-2018 projects with the highest scores, pooled across years.")
    md += ["", "Within each year, LASSO's top 20% of projects (count) vs. that year's average:", "",
           "| Year | As reported | Gap |", "|---|---|---|"]
    print("\n  LASSO top 20% within each year (built %, x year average): as reported | gap")
    for t in OOT:
        i = yrs == t
        cells = []
        for p in S["LASSO logistic"]:
            top, avg = lift_top20(y[i], p[i])
            cells.append(f"{100*top:.1f}% ({top/avg:.2f}x)")
        print(f"   {t}: {cells[0]} | {cells[1]}   (avg {100*y[i].mean():.1f}%)")
        md.append(f"| {t} (avg {100*y[i].mean():.1f}%) | {cells[0]} | {cells[1]} |")

    # ---- C. money slide
    md += ["", "## C. Money slide (notebook 04's method): top 25 a year, 2015-2018", ""]
    for label, idx in [("as reported", 0), ("gap", 1)]:
        waste, share = money(P, y, S["Historical rate (region x tech)"][idx], S["LASSO logistic"][idx])
        cut_rule = 1 - waste["Rule of thumb"] / waste["Random picks"]
        cut_model = 1 - waste["Our model"] / waste["Random picks"]
        beyond = 1 - waste["Our model"] / waste["Rule of thumb"]
        print(f"\nC. Money slide, {label}: waste per MW built ($k) "
              + ", ".join(f"{k} {v:.0f}" for k, v in waste.items())
              + f"  | rule cuts {cut_rule:.0%}, model {cut_model:.0%}, model beyond rule {beyond:.0%}")
        print(share.round(1).to_string())
        md += [f"### {label.capitalize()}", "",
               "Waste per MW built (top 25 a year by chance x MW, ${:.2f}M per failed project): ".format(COST / 1e6)
               + ", ".join(f"{k} **${v:.0f}k**" for k, v in waste.items())
               + f". The rule of thumb cuts waste {cut_rule:.0%} vs. random; the model {cut_model:.0%}; "
               f"the model's own gain over the rule of thumb is {beyond:.0%}.", "",
               _md_table(share.round(1)), ""]
    out = config.ROOT / "reports" / "gap_check.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nwrote {out.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
