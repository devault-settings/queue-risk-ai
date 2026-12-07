# Deck revisions after the TA review (Dec 7)

For Sara: exact replacement text for the Google Slides deck "Project1_Queue Risk AI", slide by slide, then a summary of what changed in the repo for each review item. Every number below comes from a command in the repo; the command is named next to it.

**The main change:** the 2015–2018 validation now respects the 5-year gap, as the test does. Each 2015–2018 entry year is scored by a model trained only on projects at least 5 years older, so it only uses outcomes a fund could have known. The headline numbers drop, but the story holds: the model still beats the rule of thumb, and the recommendation becomes "wait for the agreement and use the model to prioritize diligence."

---

## Slide-by-slide text

### Slide 1 (title)
No change.

### Slide 2 (the opportunity)
Label each rate as capacity or projects.
- "**13%** of the **capacity** that joined US queues from 2000 to 2020 was running by end-2025" (12.6%; `python -m queue_risk.strategy`)
- "**7–20¢** per watt is what funds pay today, by waiting for the interconnection agreement, a median **2.6 years** after entry" (2.6: `strategy`; prices: sourced inputs, `docs/assumptions.md`)
- "**2–5¢** per watt at entry, but picking at random, only **5.9% of the capacity** backed was built within 5 years" (`strategy`, 2015–2020 cohorts)

### Slide 3 (the queue flood)
Title: "Queue entries rose almost 5× from 2014 to 2020, while the share of **projects** built within 5 years fell from 20% to 3%" (notebook 04, cell "The numbers")

### Slide 4 (data and model)
- "**10,700** projects with known outcomes from 6 regional grid operators, out of 38,066 in Berkeley Lab's queue records" (no change)
- "**25** facts known on day one…" (no change)
- Replace the text box: "**572** paragraphs of local-opposition reports (515 with a clear outcome), read by an AI model that got **80 of 90** human-checked paragraphs right (AUC 0.96). An LLM drafted 472 of the 572 labels; people labeled the 100 used for testing." (`docs/model_log.md`, Nov 18 entry; notebook 02)
- Replace the opposition line: "Counties with earlier local fights built 5.2% of projects, against 9.2% elsewhere. Adding opposition didn't improve the ranking on 2015–18 and added +0.01 AUC on 2019–20, so we use it as a warning sign to check, not a model input." (notebook 03; `reports/final_run_log.md`)
- Footer: "The question: will a project be running within 5 years of joining the queue? Learned from 2005–14; validated on 2015–18 using only outcomes known 5 years earlier; tested once on 2019–20."

### Slide 5 (does it work)
Title: "The model ranks projects better than the industry's rule of thumb: its top 20% got built about 1.6× as often as average"

Table, "Built project ranked above a failed one, out of 100 pairs" (AUC × 100):

| | 2015–18 (validation) | 2019–20 (final test) |
|---|---|---|
| Coin flip | 50 | 50 |
| Rule of thumb: past build rate by region and technology | 57 | 59 |
| **Our model** | **63** | **61** |
| Gradient boosting (a more complex model) | 59 | 53 |
| Random forest (a more complex model) | 58 | 45 |

(`python -m queue_risk.gapcheck` → `reports/gap_check.md`; test: `reports/final_run_log.md`)

Callout: "**1.6×**: the model's top 20% were built 14.5% of the time against 8.8% on average (2015–18), and 6.1% against 3.7% on the final test (2019–20)."

Second line: "A fund that reviews only the top fifth gets about 1.6× the hit rate for the same effort. More complex models did worse on newer projects."

Footnote: "2015–18: each year scored by a model trained only on projects at least 5 years older, the same gap as the final test. 2019–20: scored once, with settings frozen in advance."

### Slide 6 (the money)
Title: "Ranking by expected MW cuts wasted money by about 70%; the model trims another third beyond the rule of thumb"

Charts: replace both with the regenerated `reports/figures/14_wasted_per_mw.png` and `15_top25_share_built.png` (notebook 04). Both now rank by chance × size. Values: random $343k, rule of thumb $96k, model $62k per MW built. The top 25's share of capacity built was 30% / 13% / 9% / 4%, against 20% / 10% / 8% / 4% for all projects.

Footnote (replaces "2017-18 fell short… not because the model weakened"): "Only 2015's top 25 cleared the 28% break-even. In 2016–18 they were built at about the rate of all projects that year, as only 4–10% of new capacity got built."

Optional second sentence, if there's room: "Counting projects instead of capacity, the top fifth still beat its year's average in 2017–18 (1.7× and 2.2×)." (`gapcheck`, within-year table)

Source line: "Top 25 projects a year, 2015–18, ranked by chance of being built × size; each year scored by a model trained only on projects at least 5 years older. $4.95M lost per failed project. Break-even 18–43% across cost scenarios (median 28%). Costs: NREL ATB 2025, FERC Order 2023, NREL benchmarks, SEC filings."

### Slide 7 (recommendations)
- **Screen:** "Score each year's new queue projects and send the top 20% to due diligence." (no change)
- **Decide:** "Today, wait for the interconnection agreement. Back early only if the model's recalibrated forecast for its top picks clears the ~28% break-even; in 2015–20 it never did. Treat opposition as a warning sign." (`python -m queue_risk.calibrate`; post hoc on 2019–20 in `reports/posthoc_log.md`)
- **Maintain:** "Retrain each year on the newest projects with known outcomes, and recalibrate to the latest known build rates. Watch projects that joined after 2023, when new federal rules began discouraging speculative requests."
- Limitations line (replaces the current footer): "Limits: the model ranks projects but doesn't explain why they succeed (not causal); rankings carry across years, probabilities don't; an LLM drafted most opposition labels."

---

## What changed for each review item

| # | Item | What changed | Old → new | Command |
|---|---|---|---|---|
| 1 | Validation looks ahead | `split.rolling_folds(gap=)`; new `queue_risk.gapcheck` re-scores 2015–18 and rolling CV at the frozen settings with the 5-year gap (no re-selection). README, model log and slides 4–6 now quote the gap numbers. | LASSO 2015–18 AUC 0.686 → **0.633** [0.604, 0.664]; rule of thumb 0.594 → 0.567; pairs 69 vs 59 → **63 vs 57**; top-20% lift 2.0× → **1.64×**; rolling CV LASSO 0.629 → 0.585 | `python -m queue_risk.gapcheck` |
| 2 | Slide 6 credits the model with the rule of thumb's savings | Slide 6 title compares against the rule of thumb. | "cuts waste 85%" → rule of thumb **72%**, model **82%**, model vs. rule **35%** less ($343k / $96k / $62k) | `gapcheck`; notebook 04 |
| 3 | Slide 6 footnote contradicts its chart; two rankings | Notebook 04 ranks both charts by chance × MW and prints each cohort's MW-weighted average. Footnote rewritten to match. Figures 14 and 15 regenerated. | Top 25 MW built 56/37/11/4% (ranked by chance, no gap) → **30/13/9/4%** vs. cohort 20/10/8/4% | notebook 04 |
| 4 | "Decide" rule can't be applied at entry | New `queue_risk.calibrate`: shifts the model's log-odds to a build rate known at entry (two targets, below). The rule is restated in terms of the recalibrated forecast, with the plain recommendation (wait, use the model to prioritize diligence) and a limitations line. | The recalibrated top-25 forecast never cleared 28% (2015–20), so the rule says "wait" every year. That's right in 5 of 6 years; 2015 actually cleared it (30%). | `python -m queue_risk.calibrate [--posthoc-test]` |
| 5 | Text numbers differ; opposition "to reconcile" | One set of numbers everywhere: 572 paragraphs (515 resolved), 80 of 90 right, AUC 0.962, 472 LLM-drafted. Reconciled: notebook 03 rerun on the current code. Paul's +0.011 came from a weaker first-stage fit in the old outputs; on the current model, opposition adds +0.003 within-year and +0.001 pooled (CIs include 0). The "20 → 16 built" shortlist loss is also gone (23 → 23). | +0.011 vs. +0.001 → **+0.003 / +0.001** (validation); test +0.010 unchanged | notebook 03; `python -m queue_risk.stack` |
| 6 | README must be one page | Rewritten to about 500 words plus one results table, with the test as its own column. Detail stays in `docs/README_detailed.md`. | about 800 → about 500 words | — |
| 7 | README doesn't reproduce the impact numbers | Commands for `strategy`, `gapcheck`, notebook 04, `stack`, `calibrate`, each with its slide; the `--final` runs are marked as done and not to repeat. `strategy` now also prints the 13% figure. | — | see README |
| 8 | Smaller fixes | Slide 5 gets a 2019–20 column (plus the complex models); slide 2 rates are labeled capacity vs. projects; slide 3 says projects. | — | — |

**Recalibration targets (item 4).** For entry year t: *latest-closed* = the 5-year build rate of cohort t − 5 (the review's proposal). *Early-signal* = the 2-year build rate of cohort t − 2, times the 5-year / 2-year ratio of closed cohorts. Latest-closed misses badly under drift: it targets 20% for 2019, when 4.6% were built. Early-signal tracks the actual rates (2.0% vs. 4.6% for 2019; 3.3% vs. 3.0% for 2020), but it was designed after seeing the rates, so treat it as exploratory. Either way, the recommendation doesn't change.

## Results that got weaker
- 2015–18 LASSO AUC 0.686 → 0.633 and top-20% lift 2.0× → 1.64× under the 5-year gap. It still beats the rule of thumb (0.567), and the gap version agrees with the test (0.613, 1.65×).
- Money: the model's saving vs. random is 82% (was 85%), and the rule of thumb's is 72% (was 81%). The model's own gain over the rule grows to 35% (was 25%).
- Back-early: only 2015 clears the break-even (was 2015–16). 2016 drops from 37% to 13%.
- Opposition on validation is now about zero, and the old shortlist argument (20 → 16) no longer holds. The decision (flag, not input) rests on the null validation result. The small test gain makes it worth re-testing when the model is retrained.

## Left undone
- **The video:** it's already recorded with the old numbers (85%, 2×, "cleared in 2015 and 2016"). The script in `docs/video_script_and_deck_notes.md` is updated, but the recording isn't. Re-record the money and results lines if there's time.
- **The Google Slides deck itself:** not edited here; paste the text above.
- **The demo page** (`demo/`) still scores 2015–18 with the first-reported fit (one model trained on 2005–14; its checkpoint is the frozen 0.686). It's labeled as such on the page and appears in the recorded video, so it was left alone.
- **`pipeline` (model selection) still uses gap = 1.** Re-selecting with the gap would break the frozen-test protocol, so it's reported as a sensitivity check only.
