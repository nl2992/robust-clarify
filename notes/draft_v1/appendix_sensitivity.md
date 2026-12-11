# Appendix C. Sensitivity of the sign to the map, question cost and deferral loss

Script `scripts/sensitivity_mu_cost.py`, run once (370 s, CPU, no LLM calls). It first reproduces the Table 1b plug-in minus always-stop value at (0.7, 0.2), n of 10 (sweep seed, six draws) to 1e-9. The grid then uses the 176 ProductRecommendation tasks with at least two questions, four draws per task, seeds 7000 + 10 × profile index + n (n of 0 for exact), family bootstrap with B of 800. Controllers are the frozen ones (penalty 0.02); the table reports plug-in minus always-stop. The full grid (264 cells: reference reliability 0.6, 0.7, 0.8, 0.9, 1.0 and matched, crossed with cost 0.02, 0.05, 0.10; deferral 0.15 and 0.40 at the paper map and the matched map) is in `data/processed/sensitivity_mu_cost.json`.

| condition | (0.7, 0.2) n=10 | (0.7, 0.2) n=50 | (0.5, 0.3) n=10 | (0.5, 0.3) n=50 | random n=10 | random n=50 |
|---|---|---|---|---|---|---|
| paper (map 0.8, cost 0.05, deferral 0.25) | +0.0152 [+0.0134, +0.0171] | +0.0076 [+0.0063, +0.0090] | +0.0135 [+0.0101, +0.0173] | −0.0000 [−0.0000, +0.0000] | −0.0056 [−0.0096, −0.0015] | −0.0199 [−0.0232, −0.0167] |
| cost 0.02 | +0.0009 [−0.0005, +0.0025] | −0.0025 [−0.0038, −0.0014] | +0.0196 [+0.0163, +0.0234] | +0.0004 [+0.0000, +0.0009] | −0.0157 [−0.0208, −0.0106] | −0.0305 [−0.0345, −0.0263] |
| cost 0.10 | +0.0208 [+0.0180, +0.0237] | +0.0016 [+0.0009, +0.0024] | +0.0059 [+0.0033, +0.0087] | −0.0000 [−0.0000, +0.0000] | +0.0033 [+0.0001, +0.0069] | −0.0077 [−0.0098, −0.0058] |
| map matched to the profile | −0.0063 [−0.0076, −0.0050] | −0.0091 [−0.0104, −0.0078] | +0.0042 [+0.0034, +0.0051] | +0.0008 [+0.0005, +0.0012] | −0.0266 [−0.0304, −0.0227] | −0.0324 [−0.0362, −0.0288] |
| deferral loss 0.15 | +0.0139 [+0.0110, +0.0165] | +0.0003 [+0.0000, +0.0008] | +0.0031 [+0.0012, +0.0053] | −0.0000 [−0.0000, +0.0000] | +0.0041 [+0.0017, +0.0069] | −0.0027 [−0.0038, −0.0016] |
| deferral loss 0.40 | −0.0460 [−0.0512, −0.0411] | −0.0496 [−0.0540, −0.0454] | +0.0167 [+0.0143, +0.0191] | +0.0058 [+0.0046, +0.0069] | −0.0536 [−0.0608, −0.0461] | −0.0636 [−0.0696, −0.0568] |
| matched map, deferral 0.40 | −0.0527 [−0.0576, −0.0483] | −0.0534 [−0.0578, −0.0489] | +0.0036 [+0.0022, +0.0050] | +0.0012 [+0.0003, +0.0021] | −0.0672 [−0.0746, −0.0600] | −0.0732 [−0.0809, −0.0656] |

Table C1. Plug-in minus always-stop loss (negative: asking beats never asking), 95 percent family-bootstrap intervals. The "matched" map is built from the true channel and is a diagnostic, since a deployed system lacks it. Reference reliabilities 0.6 to 1.0 with no misleading replies gave identical results in every cell, so they are not tabulated: the continuation action for each reply does not change. Oracle ask rates at (0.7, 0.2), n of 10: 0.024 under the paper map, 0.476 under the matched map. Exploratory: these families were used in earlier rounds.


### C.2 True-advantage account

| Profile | Map | Share of draws with A* > 0 | Mean A* when A* > 0 | SD of error e | Plug-in ask rate | Harmful-ask rate | Mean A of asked question |
|---|---|---|---|---|---|---|---|
| (0.7, 0.2), n of 10 | paper | 0.024 | +0.0234 | 0.087 | 0.501 | 0.483 | −0.0304 |
| (0.7, 0.2), n of 10 | matched | 0.476 | +0.0233 | 0.044 | 0.653 | 0.239 | +0.0097 |
| (0.7, 0.2), n of 50 | paper | 0.027 | +0.0283 | 0.040 | 0.322 | 0.297 | −0.0236 |
| (0.7, 0.2), n of 50 | matched | 0.494 | +0.0233 | 0.020 | 0.605 | 0.143 | +0.0151 |
| (0.5, 0.3), n of 10 | paper | 0.000 | — | 0.096 | 0.091 | 0.091 | −0.1482 |
| (0.5, 0.3), n of 10 | matched | 0.018 | +0.0068 | 0.026 | 0.169 | 0.156 | −0.0248 |
| random, n of 10 | paper | 0.330 | +0.0625 | 0.097 | 0.418 | 0.182 | +0.0135 |
| random, n of 10 | matched | 0.602 | +0.0546 | 0.033 | 0.598 | 0.104 | +0.0445 |

Table C2. A* is the true advantage of the better question, A* = max over q of (stop risk minus ask risk under the true channel and the fixed map). A of the asked question is the same quantity for the question plug-in selects, so a harmful ask (A < 0) can occur while the other question has a positive advantage. The error e = Â − A is taken over both questions. Shares and rates use 704 task-draws, conditional means use the qualifying draws, and the error SD pools 1,408 question-level errors. Same draws as Table C1 (`true_advantage.py`, seeds 7000 + 10 × profile index + n). The conditional mean is undefined (—) when no draw has A* > 0. The matched map is a diagnostic. Exploratory.
