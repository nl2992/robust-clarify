# S3: matched-format pilot on LLM-simulated users (2026-12-02)

Runner `scripts/run_format_pilot.py`, analysis `scripts/analyse_format_pilot.py`, replay `scripts/replay_format_sessions.py`. Data: `experiments/format_pilot/replies.csv` (70 raw replies), `summary.csv`, `replay.csv`. Budget: Codex, `gpt-6-luna`, low effort, 90 of 100 calls used (20 of them wasted on a first design that handed the simulator the answer; see `llm_budget.md`). Questions are templated from `src/rclarify/formats.py` (open, choice, binary-decomposed into 2 bits, assumption-confirmation), so information is held fixed by construction; only the simulated user calls the LLM. 7 needs, each with 4 options.

Personas: **vague** knows only a goal ("looks identical on every device, nobody can edit it"), never an option name; **specified** knows the exact option. Neither persona is told how to treat any format. Grading is deterministic (an answer names one option, or gives yes/no); raw replies are kept.

## Answer rate by format (7 needs; Wilson 95% in brackets)
| persona | open | choice | binary (both bits) | assumption |
|---|---|---|---|---|
| vague | **0/7** [0, .35] | 5/7 [.36, .92], 1 ambiguous | **7/7** [.65, 1] | 6/7 [.49, .97], 1 wrong |
| specified | 7/7 | 7/7 | 7/7 | 7/7 |

Label fully and correctly recovered (vague): open 0, choice .71, binary 1.00, assumption .71. Specified: 1.00 everywhere.

## Reading
- **RC-WP1 gate met in simulation:** with information fixed, a vague simulated user gives no usable answer to the open question (0/7) and usable answers to the closed ones (binary 7/7). The specified control shows no format effect, as it should.
- **Caveats, all of which matter:**
  - The vague persona is built so that it cannot name an option unprompted. Part of the open-format gap is therefore mechanical: its open replies restate the goal, which carries information but names no option, and the grader counts that as no answer.
  - Two closed-format misses are genuine "I haven't picked" replies that the persona prompt allows, one of them graded as a wrong confirmation. So confirmation questions can also pick up wrong yes/no answers (accuracy 5/6).
  - n = 7 needs, one model, one draw per cell, a simulator and not people. This is a stress test, not evidence about real users (fatal-flaw F3 stays open).
- **Consistency with the sandbox:** the measured vague user (open ≈ 0, closed formats .7 to 1.0) matches the "closed-only" user type (0.15 open, 0.9 yes/no) used in the answerability sandbox. The mixture of such users in a real population is not measured here.

## Zero-call replay across sessions (stored replies; 500 random need orders; cost = question cost + 10 × (1 − [truth in S]/|S|))
| vague user | mean cost | sessions 5 to 7 |
|---|---|---|
| answer now | 7.50 | 7.50 |
| ask open once (cap) | 8.50 | 8.50 |
| repeat open | 10.50 | 10.50 |
| shared rate + carry-over | 2.57 | 2.59 to 2.62 |
| **per-format rate + carry-over** | **2.03** | 1.87 to 2.22 |
| format oracle | 2.00 | 2.00 |

Specified user: every policy 1.00 except answer-now (7.50), so the per-format agent pays no penalty where formats do not matter.
Per-format learning is 21% below the pooled-rate agent on this population (2.03 vs 2.57) and within 2% of the oracle. With an assumed 50/50 mix of vague and specified users the gap would be 15%, but the mix is an assumption, not data. Order is the only randomness (replies are fixed), the open-only policies are weak by construction here, and 7 needs is a small base. This is a replay on stored replies, not new dialogues.

## Status of the claim
Supported, in a simulator and on one backbone: answerability depends on question format for a vague user, and an agent that learns per format across sessions recovers most of the oracle gain. Not yet supported: independent personas, more than one backbone, a realistic population mix, live multi-session dialogues, human evidence. Next options: DeepSeek (`deepseek-flash`) as a second backbone for the same table (about 80 calls, key already saved), and a few more needs.

---
# Second backbone: deepseek-flash as the simulated user (2026-12-02)

Same 7 needs, templated questions, personas and graders (`--backend deepseek`; temperature 0; cache `experiments/results/llm_cache_deepseek/`). 70 live calls (10 smoke test on need 0, 60 for needs 1 to 6), well inside the 90-call cap. The key was read from the user-level environment variable at call time; a scan of the repo found no key material. Both graders are reported: strict (names exactly one option, or leading yes/no) and lenient (the option the reply affirms: "a PDF, not Excel or CSV"; first sentence otherwise). The lenient grader was added after seeing DeepSeek's verbose replies and is applied to both backbones; it changes only 1 cell on Codex and 1 on DeepSeek.

## Needs answered (of 7), vague persona
| backbone | grader | open | choice | binary | confirm |
|---|---|---|---|---|---|
| gpt-6-luna | strict / lenient | 0 | 5 / 6 | 7 | 6 |
| deepseek-flash | strict / lenient | 0 | 3 | **0** | **0** |

Specified persona: gpt-6-luna 7/7 in every format; deepseek-flash 7/7 in open, choice and confirm, 5/7 (strict) or 6/7 (lenient) in binary.

## Replay across sessions (stored replies, 500 random orders, vague user, mean cost)
| backbone | answer now | shared rate | per-format rate | format oracle |
|---|---|---|---|---|
| gpt-6-luna | 7.50 | 2.57 | **2.03** | 2.00 |
| deepseek-flash | 7.50 | 6.94 | 6.94 | 5.29 |

Same result under both graders. On deepseek-flash the per-format learner ties the shared-rate agent and sits only 7% below answering immediately; the oracle (5.29) would need to know from session 1 that only the multiple-choice format works, and seven sessions are too few to learn that at a 3/7 answer rate.

## Reading
- **The direction replicates, the size does not.** Open is the worst format on both backbones (0/7). But luna's vague user can recognise the right option in closed formats (binary 7/7), while deepseek-flash's vague user mostly keeps saying it has not picked an option, in every closed format except multiple choice (3/7).
- **Simulator validity is the main finding.** What a "vague" user does depends on how the simulator reads the persona sentence, not only on the question format. That is fatal-flaw F3 in practice: the format effect is a property of the simulator and prompt as much as of the users. It also fits the method's premise that which format works must be learned per user, but it means no population-level claim is safe from simulated users.
- **The "learn how to ask" gain is backbone-dependent:** −21% against pooled rate on gpt-6-luna, 0% on deepseek-flash. The gate asks for at least three materially different backbones and a replication outside the sandbox; the pilot has two, and they disagree.
- Limits are the same as before: 7 needs, a single draw per cell at temperature 0, simulated users only. A persona wording that states "you would recognise the right option when shown" would probably move DeepSeek, but that would be tuning the persona to the result, so it is a sensitivity check, not a fix.

---
# Persona-wording sensitivity on deepseek-flash (2026-12-02; sensitivity check, not a fix)

New persona `vague_recog`: same goal text, but "you have not named a specific option yourself, but you would recognise the right one if you saw it among options." 35 live calls (7 needs × 5 questions), `--personas vague_recog`. Not run on gpt-6-luna (10 Codex calls left of the cap). This wording was written after seeing the plain persona fail on DeepSeek, so it is tuning to a result and is reported only as a sensitivity analysis.

Needs answered (of 7), deepseek-flash, strict grader (lenient identical except specified/binary 6/7):
| persona | open | choice | binary | confirm |
|---|---|---|---|---|
| vague | 0 | 3 | 0 | 0 |
| vague_recog | 1 | 5 | 4 | 5 |
| specified | 7 | 7 | 5 | 7 |

Replay (500 orders, mean cost, vague_recog user): answer now 7.50, **shared rate 2.14, per-format rate 2.33**, format oracle 1.57.

## Reading
- **The format effect is robust in direction, not in size.** Open is the worst format for every vague persona on both backbones (0 to 1 of 7). How well the closed formats work depends on the wording of the persona and the backbone: choice answered 3/7 or 5/7 on DeepSeek, binary 0/7 or 4/7.
- **The learning advantage is not robust.** Per-format learning beats the pooled-rate agent by 21% on gpt-6-luna (vague), ties it on deepseek-flash (vague), and is 9% worse on deepseek-flash (vague_recog). The pooled-rate control here already chooses among formats by expected gain, so it is a strong control; it only loses when open fails consistently and the closed formats succeed consistently, as on luna.
- **Consequence for the claim:** "learn how to ask" cannot be stated as a general method win. What the pilot supports is the matched-format observation (answerability falls for open questions, with information fixed) and the fact that the benefit of per-format learning depends on the user model.

---
# CORRECTIONS after the independent review (2026-12-02, `RESEARCH_REVIEW_EMPIRICAL.md`)
The review (gpt-6-astra, effort high, inline bundle) found real errors in the sections above. They were checked against the code and files, and the paper (`paper/empirical/main.tex`) now uses the corrected numbers. The sections above are kept as the record of what was first reported.

1. **The "lenient" replay was never lenient.** `scripts/replay_format_sessions.py` took the lenient flag from the command line but never passed it to the grader, so the statement "same result under both graders" was unsupported. The corrected replay is `scripts/replay_v2.py`; with a genuinely lenient grader the gpt-6-luna numbers change (per-format learner 1.84, pooled 3.50).
2. **The "format oracle" was not an oracle.** It was a greedy rate-based chooser. A fixed choice-then-binary sequence costs 1.57 on gpt-6-luna against 2.00 for it and 2.03 for the per-format learner. The v2 ceiling is the best fixed sequence found by enumeration.
3. **Binary success was defined inconsistently** (either bit for the learner, both bits for the rates) and the question budget was not enforced (a policy could spend 4 units). v2 counts a binary format as a success only when both bits narrow the options, and enforces 3 units.
4. **State-independent gains.** The value of a format did not depend on the options still possible. v2 computes it from the current candidate set.
5. **Statement "every policy costs 1.00 for the specified user" was false:** answering now costs 7.50 and the binary pair 2.00.
6. **"Label recovered" for confirmation counted a correct reply, not label recovery.** The paper no longer reports it.
7. **The 500 sampled orders were replaced by all 5,040 orders.**

## Corrected replay (v2: budget 3 units, strict grading, vague user, mean cost per session)
| condition | answer now | choice, then binary | best fixed seq. | leave-one-need-out | pooled | per-format |
|---|---|---|---|---|---|---|
| gpt-6-luna | 7.50 | **1.57** | 1.57 | 1.57 | 4.52 | 2.35 |
| deepseek-flash | 7.50 | 6.43 | 5.29 (choice only) | 5.29 | 6.35 | 6.79 |
| deepseek-flash, recognition wording | 7.50 | **1.57** | 1.57 | 2.50 | 2.95 | 2.33 |
Lenient grader, gpt-6-luna: per-format 1.84, pooled 3.50, best fixed 1.29, leave-one-need-out 2.07 (`experiments/format_pilot/replay2_*`). Per-format learning beats pooled on 2 of 3 conditions, loses on one, and the best fixed sequence beats it everywhere (in sample) and in 2 of 4 leave-one-need-out cells.

## Wasted calls caused by my errors (logged in `llm_budget.md`)
- The first semantic judge run (175 DeepSeek calls) returned empty outputs because deepseek-flash spends its tokens on reasoning and I capped them at 16; the parser silently defaulted to "all four options". Fixed (1,500 tokens, one retry at 4,000, explicit empties file, no silent default).

## Other review findings reflected in the paper
- Cap 1 and the "never ask" agent are **soft**: the agent is re-prompted to commit and may still ask (cap 1 asked more than one question on 3 of 28 tasks; clean mean 1.18).
- The gate + persona saving is 26 fewer questions for one fewer successful task; the sign reverses if a failed task costs more than 26.
- Session 6 is not cumulative cost: on mixed users the cap (53.1) is cheaper than the per-format rate (53.6) over six sessions.
- On closed-only users answering now (10.14) beats both carry-over controls, so the per-format gain is 11.6% against it and 12.0% against cap + carry-over.
- A cap with carry-over costs 17.9% more than a pooled rate on cooperative users.

---
# Semantic reading (blind judge) overturns the format headline (2026-12-02)
Scripts `judge_format_replies.py`, `analyse_semantic.py`, `replay_v2.py semantic`; data `experiments/format_pilot/semantic.csv`, `semantic_summary.csv`, `replay2_*_semantic.csv`. Judge: deepseek-flash, blind to gold, persona, backbone and need. 175 replies, 13 empty (excluded, listed in `semantic_empty.txt`), 162 non-empty; **the gold option stayed in the judge's list for 162 of 162** (a random narrowing would not do this). Judge v0 (175 calls) was wasted by my 16-token cap; v1 used 201 calls.

Needs whose replies narrow the options (vague user, reader) vs accepted by the parser (strict):
| | open | choice | binary | confirm |
|---|---|---|---|---|
| gpt-6-luna parser → reader | 0/7 → 5/6 | 5/7 → 6/7 | 7/7 → 6/7 | 6/7 → 5/6 |
| deepseek parser → reader | 0/7 → 6/7 | 3/7 → 5/7 | 0/7 → 5/7 | 0/7 → 2/4 |
| deepseek, recognition wording | 1/7 → 6/6 | 5/7 → 7/7 | 4/7 → 7/7 | 5/7 → 5/6 |
Mean candidate-set size for open vs choice: luna 1.50 vs 1.43, deepseek 1.57 vs 1.86, recognition 1.17 vs 1.00.

**Reading:** the large "open questions fail" gap was mostly a parser effect. Open replies restate the goal, which narrows the options without naming one.
Semantic replay (mean cost, vague user): luna pooled 1.56, per-format 1.93, best fixed 1.14; deepseek pooled 2.14, per-format 2.69, best fixed 2.00; recognition pooled 1.29, per-format 1.21, best fixed 1.00. Per-format learning is 24% and 26% worse than pooled on two conditions and 6% better on one: **no gain from learning per format when replies are read for meaning.**
Caveats: one judge model (same family as one simulator), 13 empties, validated only by gold-kept. A second reader and human labels are needed before relying on absolute counts.

# ClarifyBench no-question control (2026-12-02)
`--agent never` is soft (asked 7 questions in total with noisy users). Noisy cost 9.89, clean 10.04; success 1/28 in both. It beats the benchmark agent (11.14), the gate alone (10.29), caps (10.18, 10.29) and the persona prompt (9.93); only gate + persona (9.36) is lower, by 0.54 (5.5%), 95% CI [−2.36, +1.14]. Not asking recovers 1.25 of the 1.79 units the gate + persona saves over the benchmark agent. 91 live calls (60 + 31).
