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
- A family is the `family_id` built by the adapter (`src/rclarify/adapters/regretbench.py`): the prefix `fam_` plus the first 60 characters of the normalised prompt text. Tasks with the same opening prompt text therefore share a family, and tasks that differ within the first 60 characters do not, even if they are related. Each family is assigned to development or test by `md5(family_id) mod 2` (0 development, 1 test), so no family appears in both splits. Related records that carry different `family_id` values can land on different sides; we did not check for such leakage.
- ProductRecommendation, 289 kept tasks in 274 families: development 141 tasks in 139 families, test 148 tasks in 135 families. The ProductRecommendation scripts of rounds 5, 6, 8, 9, 10, 11 and the sweep keep only tasks with at least two questions: 176 tasks in 170 families, development 94 tasks in 93 families, test 82 tasks in 77 families (the sweep pools both). The full counts apply only to the adapter; the ODQA scripts keep records with one or more questions. OpenDomainQA is not split. The frozen evaluation (Table 3) was run once on it with parameters fixed in advance. The absolute-loss run (Section 5.1) and the flip decomposition (Section 5.4) were run on the same records afterwards, as descriptive analyses; each record is its own family, so record-level and family-level resampling coincide there.
- ProductRecommendation: 377 instances (289 after exclusions); OpenDomainQA test: 6,286 (3,407 after exclusions). Exclusion reasons (invalid schema, fewer than two intents, no usable questions) are counted by the adapter, which reports `invalid_schema` for schema errors.
- Human pack: 100 items from 48 tasks (12 dev, 36 test), two raters (project members), kappa 0.67.

## A.4 Map from results to scripts

Seeds are for `numpy.random.default_rng`; n is the number of sampled replies per intent. Draws are independent repetitions per task (belief, channel and estimate redrawn). B is the bootstrap size. All ProductRecommendation runs use the first two questions of each task. "PR" is ProductRecommendation, "ODQA" is OpenDomainQA.

| Result | Script | Subset | Seed | Draws | B |
|---|---|---|---|---|---|
| Table 1, Table 2, sweep | `sweep_sample_size.py` | PR, 176 tasks with at least two questions, development and test families pooled | 4040 + n + int(100 beta) (n of 0 for exact) | 6 | 600 |
| Table 1b | `table1_intervals.py` (reuses sweep cells and seeds) | same 176 tasks | same as sweep | 6 | 2,000 |
| Section 5.1 absolute losses | `abs_loss_odqa.py` | ODQA, 3,407 records, up to two questions | 777 + n | 2 | none (means only) |
| Table 3, frozen evaluation, all five profiles, plus absolute losses against never asking (rerun with `precheck_round12.py` extended; reproduces earlier numbers exactly) | `precheck_round12.py` | ODQA, 3,407 records, one record per family, no tuning | 12000 + n | 4 | 800 |
| Section 5.4 flip decomposition | `precheck_round13.py` | ODQA, 3,407 records | 1300 + (n or 0) (n of 0 for exact) | 2 | none |
| Table C1, sensitivity grid (Section 5.7) | `sensitivity_mu_cost.py` | PR, 176 tasks, first two questions | 7000 + 10 × profile index + n (n of 0 for exact) | 4 | 800 |
| Table C2, true-advantage account (Section 5.7) | `true_advantage.py` | PR, 176 tasks, first two questions, same draws as C1 | 7000 + 10 × profile index + n | 4 | none |
| Table B1, common development harm budgets | `precheck_round11.py` | PR, development families select, test families (82 tasks, 77 families, after the two-question restriction) evaluate | 1100 + n (development), 1200 + n (test) | 4 | 800 |
| Penalty and ball tuning, profile set | `precheck_round5.py` | PR, two-question subset: development 94 tasks (93 families), test 82 tasks (77 families) | 20261203 + 3n | 4 | 800 |
| Earlier penalty versus ball comparison | `precheck_round8.py` | PR, same two-question split (94 and 82 tasks) | 777 + n | 4 | 800 |
| Shared-bias reliability correction (Appendix B.2) | `precheck_round6.py`; round 7 repeats round 5 with a label-free proxy | PR, same two-question split (94 and 82 tasks) | 20261203 + int(1000 sigma) (round 6) | 4 | 600 |
| Confidently wrong forecasts (Appendix B.2) | `precheck_round9.py` | PR, same two-question split (94 and 82 tasks) | 99 | 4 | 600 |
| Human pack, forecasts | `run_pack_forecast.py`, `analyse_pack_forecast.py` | 100 items, 48 tasks | md5 of (base seed 0, task, question, intent, sample index) | m = 5 samples per intent | 2,000, resampling the 48 tasks with items kept together (`analyse_pack_intervals.py`, seed 0) |
| Human pack, controllers | `eval_pack_controller.py` | 48 tasks (12 development, 36 test) | none (deterministic given forecasts) | none | 2,000 |

Each ProductRecommendation row that reports test results uses families that were also inspected in earlier analysis rounds, so those rows are exploratory. Chronology for the ODQA rows: the frozen evaluation (Section 5.5) was the first use of those records, with parameters fixed from ProductRecommendation development families. The absolute-loss run (Section 5.1) and the flip decomposition (Section 5.4) were run on the same records afterwards, so they are descriptive and not fresh-family results.

Question rule: the principal ProductRecommendation scripts use the first two questions of each task. Table 1 and the sample-size sweep use the 176 tasks with at least two questions, not the full 289 kept tasks.

## A.5 Tuning and selection

- Parameters tuned on the development mixture only: penalty strength A, threshold tau (reliability penalty), constant lambda, TV scale m. Grids are in `precheck_round5.py` and the round scripts; test families are never used for selection.
- Round 11 (common development harm budgets, Table B1): for each harm budget h in {0.0005, 0.001, 0.0025}, every TV scale m in {0.05, 0.075, 0.1, 0.15, 0.2, 0.25, 0.35, 0.5, 0.75} and every penalty lambda in {0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.075, 0.1} is scored on development families. A setting is admissible if the larger of its mean loss increase over plug-in on the truthful and erasure_25 profiles is at most h. Among admissible settings the one with the lowest summed development loss on p70_20 and p50_30 is chosen, separately for TV and penalty, and then evaluated once on test families. Harm here is a loss increase on profiles where the forecast is right, not a matched harmful-ask rate.
- Round 5 grids: A in {0, 0.5, 1, 2, 4, 8}, tau in {0, 0.02, 0.05, 0.1, 0.15}, lambda in {0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3}, m in {0.1, 0.25, 0.5, 1.0}.
- Margins: benefit margin 0.003 (chosen after inspecting development results, so it is a post-hoc choice) and harm margin 0.005.
- TV set: row-wise, per-intent TV ball of radius m / sqrt(n) around the estimated row (radius 0 for the exact channel); the worst case over the ball is closed form (`tv_worst_row`).

## A.6 Uncertainty

- Family-level bootstrap (`boot` in `precheck_round2.py`): families are resampled with replacement, the per-record differences of resampled families are pooled, and the 2.5 and 97.5 percentiles of the resampled means are reported. Comparisons are paired: the difference is taken per record against plug-in (or against the other correction) before resampling. B is given per result in A.4; the bootstrap seed is fixed at 0.
- ODQA intervals resample records. Each of the 3,407 records has a distinct `family_id` under the prefix rule, so record-level and family-level resampling coincide. They do not capture variation across datasets.

## A.7 Forecaster runs and call ledger

- Prompts: five fixed paraphrase templates (`TEMPLATES` in `llm_forecast.py`), each stating the request, the hidden intent, the question and the numbered options, and asking for JSON `{"reply": <number>}`. Sample j of an intent uses a template and a seed derived from md5, so paraphrase variation and sampling variation are mixed in the sample disagreement. Each parsed reply is a value; an unparseable or out-of-range reply is NULL. Forecaster NULL is a parse failure, not a model of a user who gives no reply, and it is not the same as a rater marking "unsure".
- Models: Qwen2.5-1.5B-Instruct (snapshot `989aa798...`) and Qwen2.5-3B-Instruct (snapshot `aa8e7253...`), run locally. Sampling: temperature 0.7, top_p 0.95, max_new_tokens 48, five templates, m = 5 samples per question.
- Reliability signal s_hat = 0.5 * disagreement + 0.5 * contradiction; penalty = clip(A * max(0, s_hat - tau), 0, 0.5).
- Calls: 500 per model, hard-capped by `CallLedger(cap, role, split)`; ledger files `experiments/llm_dev/pack_ledger_*.jsonl`; totals in `notes/llm_budget.md` (including 1,000 pilot calls).
- Only the Qwen2.5 family was usable; no other family was reached.

## A.8 Data

- RegretBench at commit `b2978e1` (ProductRecommendation v1.0.0, OpenDomainQA v1.0.0, release 2026-07-27).
- Human replies: `experiments/human_reply_pack/` (`items.csv`, `key.json`, ratings CSVs, `human_channel.json`).
