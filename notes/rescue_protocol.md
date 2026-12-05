# Rescue protocol (RC-0), frozen 2026-12-01 before any new result

## Matched arms (every environment)
Same question generator, action menu and cost function. Arms: answer-now · ask-once · tuned cap (k chosen on DEV or a held-out task split only) · nominal VoI · SAGE-style EVPI (adapted) · ClarifyAgent-style persona inference · RA-VoI with updating disabled · shared-propensity RA-VoI · grouped RA-VoI. Returning-user arms also get cap + carry-over and shared carry-over (`notes/rescue_matrix.md` shows these are the controls that matter).

## Endpoints
Primary: decision cost (question cost + task loss). Guards: cooperative-user cost ≤ +2% vs nominal VoI; task success not worse than the best baseline; severe-failure rate. Report each arm's cost, never only the delta against the weakest baseline.

## Gates (from the assessment, unchanged)
≥10% lower cost than the strongest feasible baseline; ≥3 environments; ≥3 backbones; paired CI excluding 0 for the headline; cross-session replication outside the sandbox. Sandbox status as of today: gate met only on closed-only users (−12.0%), not on the mixed population (−4.9%).

## RC-WP1 matched-format benchmark
`src/rclarify/formats.py` renders one information need as open / choice / binary-decomposed (information-matched, checked by `same_partition`) and assumption-confirmation (a coarsening, reported separately). Tests: `tests/test_formats.py`. LLM stage (needs approval): for each of N tasks, the same need in each format, user persona simulated by a model different from the agent and from the reader; outcome = answer rate and answer correctness per format, with information fixed. A format effect counts only if it appears with the matched arms.

## RC-WP4 reader validation
Taxonomy: truthful, partial, irrelevant, contradiction, hedge. Quota ≥ 40 per class. Rule fixed now: the test replies are written by a generator model that is not the one used in the pilots, annotated by two annotators who never see the reader output; disagreements resolved by a third. The reader is frozen before the set is opened; none of the 66 observed failures may appear in it. Score with `scripts/score_reader_testset.py`, then feed `label_to_null` and `null_to_label` into the reader-noise axis of `scripts/run_ablations.py`. Annotation by me alone would not be independent, so the data step needs a human or a separate model pipeline you approve.

## Blocked on approval
New LLM calls (RC-WP2b with a cap sweep, RC-WP3, RC-WP1 LLM stage, RC-WP4 generation). Existing quota: the pilots used a Codex-based provider with a daily cap; `DEEPSEEK_API_KEY` is set in this environment but has not been used.
