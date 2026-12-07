# Queue Risk AI

**Which new clean-energy projects in the US interconnection queue will get built?**
15.071 The AI Edge (MIT Sloan, Fall 2026), Project 1 · Audrey DeVault, Paul Bustarret, Charles Loriot, Sara Alafifi

## Problem and decision
About 13% of the capacity that entered US queues in 2000–2020 was operating by end-2025. On the day a solar, wind or storage project enters the queue, we estimate **P(operating within 5 years)**, so an infrastructure fund can rank projects for early backing or due diligence.

## Data
- **Berkeley Lab *Queued Up*** (through end-2025), six operators that record completion dates (CAISO, ERCOT, MISO, NYISO, PJM, SPP).
- **Label:** built within 5 years of entry; every label is fully observed.
- **Split:** train 2005–14 (4,020 projects), validation 2015–18 (3,484), one-time test 2019–20 (3,181). 0 MW and fossil-paired projects excluded.
- **Text:** 572 paragraphs on contested projects from the Sabin Center's opposition reports (515 with a clear outcome).

## Approach
1. **Entry-time features:** technology, size, region, state; county, region × technology and grid-connection-point track records as of entry.
2. **Benchmark ladder:** rule of thumb (historical rate) → logistic → LASSO → CART → random forest → gradient boosting → TabPFN.
3. **Text:** fine-tuned DistilBERT reads each paragraph; earlier opposition in a county becomes a flag, tested as a second stage.
4. **Decision layer:** back the top 25 a year by chance × MW; waste per MW built; break-even against waiting for the agreement.

## Results (AUC)
| Model | Rolling CV 2010–14 | 2015–18, as first reported | 2015–18, with 5-year gap | **Test 2019–20 (one-time)** |
|---|---|---|---|---|
| Rule of thumb (historical rate) | 0.619 | 0.594 | 0.567 | 0.587 |
| **LASSO** (headline) | 0.629 | 0.686 | **0.633** | **0.613** [0.561, 0.666] |
| Gradient boosting | 0.673 | 0.642 | 0.591 | 0.530 |
| Random forest | 0.620 | 0.589 | 0.579 | 0.454 |

**About the 5-year gap:** the first-reported validation trained on outcomes a fund couldn't have known yet. The gap column trains only on cohorts at least 5 years older, as the test does. We quote the gap column.

- **Ranking:** LASSO's top 20% were built 1.64× as often as average on 2015–18 and 1.65× on the test. Flexible models collapsed under drift.
- **Money:** ranking by expected MW does most of the work. Against random picks, the rule of thumb cuts waste per MW built by 72%, and the model by 82%, which is 35% less than the rule of thumb.
- **Back early vs. wait:** the top 25 cleared the 28% break-even only in 2015. Probabilities don't transfer (2.3× too high on the test), and recalibrated forecasts never cleared it. **Recommendation: wait for the agreement and use the model to prioritize diligence.**
- **Text:** the reader scored AUC 0.962 (80 of 90 right) on human-labeled paragraphs. Counties with earlier fights built 5.2% vs. 9.2%. Opposition added nothing on validation and +0.010 [+0.001, +0.018] on the test, so it stays a diligence flag.

## Reproduce
```bash
pip install -r requirements.txt && pip install -e .
python tests/selftest.py               # leakage, splits, labels, gap, data checkpoints
python -m queue_risk.strategy          # slide 2: 13%, 2.6 years, 5.9%; slide 6: 28% break-even
python -m queue_risk.pipeline          # model ladder, as first reported
python -m queue_risk.gapcheck          # slides 5-6: 5-year-gap validation -> reports/gap_check.md
jupyter nbconvert --execute --inplace notebooks/04_sara_slide_figures.ipynb  # slides 3, 6 charts
python -m queue_risk.stack             # slide 4: opposition, validation
python -m queue_risk.calibrate         # slide 7: recalibrated back-early rule
```
**Already run, do not repeat:** `pipeline --final`, `stack --final`, `timeline --final` (Nov 24, signed off; [reports/final_run_log.md](reports/final_run_log.md)). Post hoc: [reports/posthoc_log.md](reports/posthoc_log.md). Text model (GPU): `notebooks/02_paul_text_models.ipynb`.

## Limitations
- **Not causal:** the model ranks odds; it doesn't say why projects succeed.
- **Drift:** build rates fell from 20% (2014 entries) to 3% (2020). Rankings transfer; probabilities don't.
- **Labels:** 472 of 572 paragraph labels were LLM-drafted; people labeled the 100 used for testing.

Details, caveats and history: [docs/README_detailed.md](docs/README_detailed.md) · [docs/model_log.md](docs/model_log.md)
