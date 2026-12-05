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
- A family is the source task identifier (`family_id`). Each family is assigned to development or test by `md5(family_id) mod 2` (0 development, 1 test), so no family appears in both splits. Related records that carry different `family_id` values can land on different sides; we did not check for such leakage.
- ProductRecommendation, 289 kept tasks in 274 families: development 141 tasks in 139 families, test 148 tasks in 135 families. OpenDomainQA is used only for one frozen evaluation and is not split; each record is its own family, so record-level and family-level resampling coincide there.
- ProductRecommendation: 377 instances (289 after exclusions); OpenDomainQA test: 6,286 (3,407 after exclusions). Exclusion reasons (invalid schema, fewer than two intents, no usable questions) are counted by the adapter, which reports `invalid_schema` for schema errors.
- Human pack: 100 items from 48 tasks (12 dev, 36 test), two raters (project members), kappa 0.67.

## A.4 Seeds and repetitions

| Script | Seed | Repetitions |
|---|---|---|
| round 5 | 20261203 + 3n | 4 draws per task per profile |
| round 8 | 777 + n | 4 draws per task |
| round 11 | 1100 + n, 1200 + n | 4 draws per task per profile |
| round 12 | 12000 + n | 4 draws |
| round 13 | 1300 + (n or 0) | 2 draws |
| abs_loss_odqa | see script | 2 draws |
| sweep_sample_size | 4040 + (n or 0) + int(100 beta) | 6 draws |
| forecaster | md5 of (task, question, sample index, base seed) | m = 5 samples |

Question rule: the principal ProductRecommendation scripts use the first two questions of each task. Table 1 and the sample-size sweep use the 176 tasks with at least two questions, not the full 289 kept tasks.

## A.5 Tuning and selection

- Parameters tuned on the development mixture only: penalty strength A, threshold tau (reliability penalty), constant lambda, TV scale m. Grids are in `precheck_round5.py` and the round scripts; test families are never used for selection.
- Round 11 (equal-harm comparison): for each harm budget h in {0.0005, 0.001, 0.0025}, every TV scale m in {0.05, 0.075, 0.1, 0.15, 0.2, 0.25, 0.35, 0.5, 0.75} and every penalty lambda in {0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.075, 0.1} is scored on development families. A setting is admissible if the larger of its mean loss increase over plug-in on the truthful and erasure_25 profiles is at most h. Among admissible settings the one with the lowest summed development loss on p70_20 and p50_30 is chosen, separately for TV and penalty, and then evaluated once on test families. Harm here is a loss increase on profiles where the forecast is right, not a matched harmful-ask rate.
- Round 5 grids: A in {0, 0.5, 1, 2, 4, 8}, tau in {0, 0.02, 0.05, 0.1, 0.15}, lambda in {0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3}, m in {0.1, 0.25, 0.5, 1.0}.
- Margins: benefit margin 0.003 (chosen after inspecting development results, so it is a post-hoc choice) and harm margin 0.005.
- TV set: row-wise, per-intent TV ball of radius m / sqrt(n) around the estimated row (radius 0 for the exact channel); the worst case over the ball is closed form (`tv_worst_row`).

## A.6 Uncertainty

- Family-level bootstrap (`boot` in `precheck_round2.py`): families are resampled with replacement, the per-record differences of resampled families are pooled, and the 2.5 and 97.5 percentiles of the resampled means are reported. Comparisons are paired: the difference is taken per record against plug-in (or against the other correction) before resampling. B = 600, 800 or 2000 depending on the script (round 5 and 11 use 800); the bootstrap seed is fixed at 0.
- ODQA intervals resample records, each treated as its own family. They do not capture variation across datasets.

## A.7 Forecaster runs and call ledger

- Prompts: five fixed paraphrase templates (`TEMPLATES` in `llm_forecast.py`), each stating the request, the hidden intent, the question and the numbered options, and asking for JSON `{"reply": <number>}`. Sample j of an intent uses a template and a seed derived from md5, so paraphrase variation and sampling variation are mixed in the sample disagreement. Each parsed reply is a value; an unparseable or out-of-range reply is NULL. Forecaster NULL is a parse failure, not a model of a user who gives no reply, and it is not the same as a rater marking "unsure".
- Models: Qwen2.5-1.5B-Instruct (snapshot `989aa798...`) and Qwen2.5-3B-Instruct (snapshot `aa8e7253...`), run locally. Sampling: temperature 0.7, top_p 0.95, max_new_tokens 48, five templates, m = 5 samples per question.
- Reliability signal s_hat = 0.5 * disagreement + 0.5 * contradiction; penalty = clip(A * max(0, s_hat - tau), 0, 0.5).
- Calls: 500 per model, hard-capped by `CallLedger(cap, role, split)`; ledger files `experiments/llm_dev/pack_ledger_*.jsonl`; totals in `notes/llm_budget.md` (including 1,000 pilot calls).
- Only the Qwen2.5 family was usable; no other family was reached.

## A.8 Data

- RegretBench at commit `b2978e1` (ProductRecommendation v1.0.0, OpenDomainQA v1.0.0, release 2026-07-27).
- Human replies: `experiments/human_reply_pack/` (`items.csv`, `key.json`, ratings CSVs, `human_channel.json`).
