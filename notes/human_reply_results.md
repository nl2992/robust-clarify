# Human reply pack: first results (2026-12-03)

Two raters (files `ratings_machine.csv` from ratings_nl, and `ratings_hyt.csv`), 100 items (26 dev, 74 test, tasks whose intents are distinguishable), `scripts/score_reply_pack.py`. Rater identity is the user plus one other person; both are project members, not naive users.

| rater | split | n | accuracy vs benchmark truthful value | unsure rate |
|---|---|---|---|---|
| machine | dev | 26 | 0.77 | 0.42 |
| machine | test | 74 | 0.61 | 0.59 |
| hyt | dev | 26 | 0.81 | 0.46 |
| hyt | test | 74 | 0.64 | 0.64 |

- Inter-rater agreement: raw 0.83, Cohen kappa 0.67 (n=100).
- Items where both raters disagree with the benchmark's truthful value: 3 of 26 dev, 22 of 74 test (30%). Items where exactly one disagrees: 5 dev, 12 test.
- Audit of seven of the 22 test items (both wrong): in each, the disclosed goal text does not determine the benchmark's value (for example goal "A sports watch, please." with truthful brand "timex", or "No, I want the mainframe." with truthful "hp"). Both raters then pick a plausible alternative or "not applicable". These are mostly label underdetermination in the controlled adapter, not user mistakes.

Consequences:
1. The benchmark's truthful value is not recoverable from the public intent description for a substantial share of items (about 30% of test items here). The synthetic "truthful" channel of rounds 1-13 therefore treats a coin-flip-like reply as truth on those items, and the "mistaken reply" profiles partly reproduce this effect without it being a user error. Claims about mistaken replies need this caveat.
2. Human consensus is a defensible evaluator channel for what a reasonable user replies given the visible goal, but the dev/test accuracies (0.61 to 0.81) are not an estimate of human error rate.
3. Raters were unsure on 42 to 64% of items, consistent with consequence 1.
4. Two raters give per-item mistaken rates in {0, 0.5, 1}; this is descriptive only. Evaluation on this pack has 74 test items, one question each, from 74 distinct families; it is a feasibility check, not a powered test.

Next: run the forecaster (blocked by shared GPU) on these 100 items and compare its predicted reply with the human reply per item; report agreement with human consensus versus agreement with the benchmark label, and whether the label-free signal s_hat is higher on items where raters were unsure or disagreed.

## Forecaster vs humans (Qwen2.5-1.5B-Instruct, local, 500 calls, 2,805 s)
Script `scripts/run_pack_forecast.py` (m=5 samples per intent, 5 paraphrases, temperature 0.7) and `scripts/analyse_pack_forecast.py`. 100 pack items; 23.2% of samples unparseable (counted as NULL).
- Forecast mode equals the benchmark truthful value on 0.56 of items; equals the human consensus on 0.70 of the 83 items where both raters agree (humans' own consensus equals the benchmark label on 0.70). Mean fraction of human replies equal to the forecast mode: 0.665.
- Baseline: always predicting option 0 matches human replies on 0.585. The forecast mode is option 0 on 73% of items, so the model beats the trivial baseline by about 0.08, not clearly more.
- The label-free disagreement signal tracks nothing reliably: Spearman with human unsure rate +0.16 (p=0.11), with rater disagreement +0.06 (p=0.55), with human reply differing from the benchmark label -0.04 (p=0.69). n=100 items from 48 tasks, not independent.
Reading: with this small local model the reliability signal is not validated and the forecast is weak against a position baseline. This supports the protocol's earlier stance that conditioning on s_hat stays an unvalidated hypothesis. Larger or different local models (Qwen2.5-3B parse 0.75 in the smoke test) are untested.

## 3B vs 1.5B vs humans (Qwen2.5-3B-Instruct, local, 500 calls, 1,731 s)
Same 100 items, m=5, same prompts and seeds. 95% intervals resample the 48 tasks (not independent items).
| | 1.5B | 3B |
|---|---|---|
| unparseable samples | 23.2% | 0.8% |
| forecast mode = human consensus (83 items) | 0.70 [0.59, 0.80] | 0.855 [0.76, 0.93] |
| forecast mode = benchmark truthful | 0.56 | 0.66 |
| mean fraction of human replies = mode | 0.665 | 0.795 |
| always-option-0 baseline vs human replies | 0.585 | 0.585 |
| mode is option 0 | 73% | 53% |
| Spearman(disagreement, human unsure rate) | +0.16 [-0.05, 0.37] | +0.23 [0.04, 0.42] |
| Spearman(disagreement, raters disagree) | +0.06 | +0.13 |
| Spearman(disagreement, human reply != label) | -0.04 | +0.14 |
Reading: the 3B model predicts what two people reply well above the position baseline (0.855 vs 0.585) and almost never fails to parse, so it is a usable forecaster for the pilot on this subset. It also slightly exceeds the humans' own consensus-vs-label agreement (0.70), which shows the benchmark label is the noisier reference. Its sample disagreement relates weakly to how unsure the humans were (rho about 0.23, interval above zero, p=0.02 uncorrected, one of three comparisons), and not to rater disagreement or to label mismatch. The label-free signal is therefore weakly supported for "human unsure" only; it remains unvalidated as a mistake-rate estimate. Descriptive: 100 items, two raters, project members.

## Frozen controllers on LLM forecasts, evaluated against human replies (CPU, no model calls)
Script `scripts/eval_pack_controller.py`. 48 tasks (12 dev, 36 test; one question each), forecast K-hat from the local model (5 samples per intent), evaluator channel = empirical distribution of the two human replies per intent, prior uniform, continuation map as in rounds 1-13. Frozen: penalty 0.02, TV m=0.1 (radius 0.1/sqrt(5)). No tuning.
| forecaster | ask rate plug-in / penalty / TV / oracle | loss plug-in | penalty - plug-in | TV - plug-in | oracle - plug-in |
|---|---|---|---|---|---|
| 3B | 0.19 / 0.19 / 0.19 / 0.19 | 0.2021 | 0.0000 [0, 0] | 0.0000 [0, 0] | -0.0156 [-0.031, -0.004] |
| 1.5B | 0.10 / 0.10 / 0.06 / 0.19 | 0.2188 | 0.0000 [0, 0] | +0.0031 [-0.003, +0.013] | -0.0323 [-0.054, -0.013] |
Reading: neither correction changes a single decision for the penalty on either model, so on real human replies there is no measurable effect (a null, with only 48 tasks and a two-rater channel). The 3B plug-in already asks at the oracle's rate (0.19), so no over-asking exists to remove, and the oracle headroom (0.016) comes from which tasks it asks about, not from how often. The 1.5B plug-in under-asks (0.10 vs 0.19), which a conservative correction cannot repair (TV asks even less, slightly worse). This matches the round-13 mechanism: the penalty helps when sampling error makes marginal asks look good under a mistaken channel; here the forecast and the human channel mostly agree. The synthetic gains are not reproduced or contradicted by this test.

## Audit of all 22 test items where both raters disagree with the benchmark label (single auditor, 2026-12-04)
In 19 the goal text is silent on the facet the question asks about (generic follow-ups such as "Don't like it. Change it", "how are you ?", or a goal about another attribute). In 3 the goal points to a reply that differs from the label (t0026 "regular soda" labelled mini cans; t0055 chopsticks labelled metal; t0083 "Oud and Agarwood perfume" labelled sweet; the last two arguable). So the earlier statement about underdetermination holds for 19 of 22 items, about 26% of the 74 test items, with the 30% figure including 3 label contradictions.

## Unnecessary and missed asks, always-stop (3B and 1.5B, 48 tasks, human channel)
Always-stop loss 0.2240. 3B plug-in: 3 unnecessary asks (excess +0.0031 per task), 3 missed asks (+0.0125), 6 correct asks; the penalty changes none. 1.5B plug-in: 2 unnecessary (+0.0073), 6 missed (+0.0250), 3 correct. The remaining headroom is mostly missed asks, which a conservative penalty cannot fix.

Correction: the pack has 48 tasks (12 dev, 36 test), not 38; earlier mentions of 38 tasks were my miscount. The test split is 36 tasks with 74 items, so the 74 items are not 74 distinct families.
