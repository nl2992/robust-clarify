# RC-WP2b: ClarifyBench with a tuned cap and persona control (real LLM, luna, 2026-12-01)

Agent and simulator `gpt-6-luna`, effort low, same 30 tasks (28 paired after the 2 mislabelled tasks, as in `notes/clarifybench_pilot.md`), canned non-answers (s = 0.5, η = 0.1) vs clean. Decision cost = (1 − coverage success) × 10 + 1 × questions. New run: cap k = 2 (`--agent capk --cap-k 2`, 57 live calls in total, ledger in `llm_budget.md`). Everything else is the earlier cached luna runs. Runs are deterministic through the cache, so the CI below is over tasks only (one seed). Script: `scripts/clarifybench_decision_cost.py --suffix _gpt-6-luna`; bootstrap: 10,000 paired resamples of the 28 tasks, seed 20261201.

| agent | clean | noisy (s=.5, η=.1) |
|---|---|---|
| RA-VoI + persona | 9.00 | **9.36** |
| persona | 9.00 | 9.93 |
| cap 1 | 9.39 | 10.18 |
| cap 2 | 9.68 | 10.29 |
| RA-VoI gate alone | 9.93 | 10.29 |
| baseline | 9.93 | 11.14 |

Paired difference of RA-VoI + persona (noisy condition), strongest control first:
| vs | difference | 95% CI | tasks changed |
|---|---|---|---|
| persona | −0.57 (−5.8%) | [−1.39, +0.29] | 8 |
| cap 1 | −0.82 (−8.1%) | [−2.43, +0.68] | 14 |
| cap 2 | −0.93 (−9.0%) | [−2.75, +0.75] | 21 |
| baseline | −1.79 (−16.0%) | [−3.64, +0.07] | 20 |

Clean condition: identical to persona (0 tasks changed, so no cooperative-user penalty against it).

## Reading
- **Gate not met on ClarifyBench.** RA-VoI + persona is 5.8% below the strongest control (persona), under the 10% bar, and every interval includes zero. The 16% figure in the earlier summary is against the unmodified baseline, which is the weakest arm.
- The tuned-cap point supports the assessment: cap 1 (10.18) is within 0.1 of the RA-VoI gate alone (10.29). The gate by itself adds nothing over a cap here; the persona prompt is what helps, and that is ClarifyAgent's mechanism, not ours.
- Success rates are low in every arm (≤ 0.25 clean), so costs move by one or two tasks. This benchmark has no question-format dependence in its simulated users, so it cannot test the narrowed claim (learn how to ask) at all.
- OR-Clarify was already known to favour cap 1 (10.80) over RA-VoI (11.70) in `notes/orclarify_pilot.md`, so the S2 cap sweep was skipped under the budget rule (a stage is skipped when an earlier result already answers its question).

## Consequence
The broad "RA-VoI beats strong baselines" claim is not supported by the real-LLM data. The only route left to the headline is the narrowed claim, which needs users whose answerability depends on question format: the matched-format pilot (S3). If S3 shows no format effect with information fixed, the paper falls back to `notes/fallback_outline.md`.

## Hard arms (2026-12-02)
Noisy users, 28 paired tasks, decision cost at c=1: hard no-question 9.64 (0 questions, 1 success), hard cap-1 10.00 (0.71 questions, 2 successes); soft no-question 9.89, soft cap-1 10.18; gate+persona 9.36; persona 9.93; benchmark 11.14. Paired bootstrap (10,000, seed 20261206): gate+persona minus hard no-question -0.286 [-2.071, +1.464]; gate+persona minus hard cap-1 -0.643 [-2.286, +0.893]; hard no-question minus persona -0.286 [-2.143, +1.679]. Hard arms block ClarifyBench's tool-error question path as well as the agent's ask_user (the v0 hard run missed that path; kept in experiments/discarded_hardcap_v0/).
