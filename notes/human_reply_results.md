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
