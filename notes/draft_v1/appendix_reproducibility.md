# Appendix A. Reproducibility details

All numbers in the paper come from scripts in `scripts/` and the module `src/rclarify/one_step.py`. Code commit at time of writing: `7d28fe7` (appendix commit follows). Python 3.13.1, NumPy 2.5.5, SciPy 1.18.1; forecaster runs used PyTorch 2.6.0+cu124 and Transformers 4.57.6 on one local Windows GPU machine. No paid API was called.

## A.1 Decision rule

- Actions: stop with the best terminal action, or defer (loss 0.25); or ask one of at most three questions (cost 0.05).
- Stop risk is the minimum over terminal actions of the expected loss under the belief b. Ask risk for question q is
  `R(q) = 0.05 + sum_{theta,y} b(theta) K(y|theta) loss(mu(y), theta)`.
- The continuation map mu is fixed and shared by all controllers. It is the Bayes action under the reference channel `ReplyChannel(0.8, 0)`, including its NULL column, so a missing or unparseable reply maps to a defined action.
- A controller asks only if its ask risk is strictly below stop risk; ties stop.
- Controllers: plug-in (estimated channel), constant penalty (lambda = 0.02 added to every ask risk), TV-ball robust, oracle (true channel; optimal only inside this fixed continuation setup, so it is a diagnostic), and always-stop.

## A.2 Channels and estimation

- `ReplyChannel(rho, mislead)` has a NULL column. Profiles: truthful, erasure_25, p70_20, p50_30, hetero_random.
- Estimator: for each intent row, draw n replies from the true row and normalise (row-wise multinomial). Estimation error is the only noise in the sampling-error experiments. Systematic shifts replace the estimated rows by rows of a channel with overstated or understated reliability.
- Empty or unparseable model replies are recorded as NULL. The parser takes the first JSON object with an integer `reply` in range; otherwise NULL. Runs fail loudly if every output is empty.

## A.3 Priors, families, splits

- Simulations: each task draws its prior from Dirichlet(2) per draw. Human-pack evaluation: uniform prior over intents.
- A task family is a hash bucket of the source record. Splits are by family, so no family appears in both development and test.
- ProductRecommendation: 377 instances (289 after exclusions); OpenDomainQA test: 6,286 (3,407 after exclusions). Exclusion reasons (invalid schema, fewer than two intents, no usable questions) are counted by the adapter, which reports `invalid_schema` for schema errors.
- Human pack: 100 items from 48 tasks (12 dev, 36 test), two raters (project members), kappa 0.67.

## A.4 Seeds and repetitions

| Script | Seed | Repetitions |
|---|---|---|
| round 5 | 20261203 + 3n | per grid cell |
| round 8 | 777 + n | |
| round 11 | 1100 + n, 1200 + n | |
| round 12 | 12000 + n | 4 draws |
| round 13 | 1300 + (n or 0) | 2 draws |
| abs_loss_odqa | see script | 2 draws |
| sweep_sample_size | 4040 + (n or 0) + int(100 beta) | 6 draws |
| forecaster | md5 of (task, question, sample index, base seed) | m = 5 samples |

## A.5 Tuning and selection

- Parameters tuned on the development mixture only: penalty strength A, threshold tau (reliability penalty), constant lambda, TV scale m. Grids are in `precheck_round5.py` and the round scripts; test families are never used for selection.
- Round 11 selects penalty and TV settings at equal harm (matched harmful-ask rate) before comparing benefit.
- Margins: benefit margin 0.003 (chosen after inspecting development results, so it is a post-hoc choice) and harm margin 0.005.
- TV set: row-wise, per-intent TV ball of radius m / sqrt(n) around the estimated row (radius 0 for the exact channel); the worst case over the ball is closed form (`tv_worst_row`).

## A.6 Uncertainty

- Family-level bootstrap, resampling families with replacement; B = 600, 800 or 2000 depending on the script (stated in each results note).
- ODQA intervals resample records, each treated as its own family. They do not capture variation across datasets.

## A.7 Forecaster runs and call ledger

- Models: Qwen2.5-1.5B-Instruct (snapshot `989aa798...`) and Qwen2.5-3B-Instruct (snapshot `aa8e7253...`), run locally. Sampling: temperature 0.7, top_p 0.95, max_new_tokens 48, five templates, m = 5 samples per question.
- Reliability signal s_hat = 0.5 * disagreement + 0.5 * contradiction; penalty = clip(A * max(0, s_hat - tau), 0, 0.5).
- Calls: 500 per model, hard-capped by `CallLedger(cap, role, split)`; ledger files `experiments/llm_dev/pack_ledger_*.jsonl`; totals in `notes/llm_budget.md` (including 1,000 pilot calls).
- Only the Qwen2.5 family was usable; no other family was reached.

## A.8 Data

- RegretBench at commit `b2978e1` (ProductRecommendation v1.0.0, OpenDomainQA v1.0.0, release 2026-07-27).
- Human replies: `experiments/human_reply_pack/` (`items.csv`, `key.json`, ratings CSVs, `human_channel.json`).
