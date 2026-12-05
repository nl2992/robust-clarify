# Expansion plan: more tasks, more experiments, more novelty (2026-11-29)

Nige asked to expand the tasks and experiments and to add novelty. Codex on Nige's machine (about 200 to 250 calls per window) is still the binding limit, so sandbox and offline work run in the container and Codex goes to the runs that need an LLM.

## Where we stand
- **Sandbox:** RA-VoI is 20 to 27% below nominal VoI from session 2, within the 2% cooperative budget (`notes/sessions.md`).
- **ClarifyBench, 21 paired tasks:** RA-VoI cuts questions by 30% and cost by 5.0% under the noisy user, and it matches the baseline with the cooperative user. The hard cap of one question per request (cap-1) is cheaper on this sample (−6.1%), because coverage never responds to the extra questions.
- **Novelty today:** a Beta gate on answer rate plus η carried across sessions. The Beta gate is close to BALAF and BA-POMDP, so the novelty rests on the clarification framing, the switch and count results, and the cross-session η step.

## 1. Novelty additions (no Codex needed)
| id | idea | why it is new | status |
|---|---|---|---|
| N1 | **Question-dependent answerability.** A user has a propensity per question type (open vs yes/no, goal vs technical detail). A non-answer to an open question should trigger an easier question, not a stop. | Prior VoI work and RA-VoI treat answerability as a user constant. The question becomes "how to ask this user", not only "whether to ask". Lemma 1 holds per question, giving Proposition 4 (switch rule). | sandbox code done (`src/rclarify/answerability.py`), runs in progress (R031) |
| N2 | **Proposition 4 (switch, not stop).** After a non-answer on group g, the agent switches to q' in group g' iff E[s_g'] G_q' > c(q') and that beats the terminal value. A shared-s agent stops in exactly the cases where E[s] falls below τ but E[s_g'] stays above. | Closed form, checkable like P1 to P3. | to write and check numerically |
| N3 | **Learning how to ask across sessions.** Carry the per-group propensity and η, so a returning user who only answers yes/no questions gets yes/no questions from the first turn. | Extends the cross-session result from "whether" to "how". | running (R031b) |
| N4 | **Decision-cost frontier over c.** Report each agent's cost for c from 0.25 to 4 (question price), with the crossover points. A fixed cap is only optimal on one band of c. | Evaluation angle that puts cap-1 and RA-VoI on one axis instead of one point. | offline from existing per-task CSVs |

## 2. More tasks
| id | task source | what it adds | Codex cost |
|---|---|---|---|
| T1 | ClarifyBench `--n 40`, then 1 and 2 follow-up tasks | longer dialogues where re-asking accumulates | about 35 calls per long task per agent |
| T2 | **Question-sensitive subset.** Tasks where the clean baseline asks 2 or more questions in one request, and a **terse user** wrapper that answers only the first detail of a multi-part question | the tasks where a cap of one question should hurt. This is the fair test of RA-VoI vs cap-1 | small: these tasks are already cached for the baseline |
| T3 | AskBench / OR-Clarify (offline pipeline, HF data fetched on Nige's machine) | a second benchmark family with plan regret as the outcome | pipeline first, then about 150 calls |

## 3. More experiments
| id | experiment | design |
|---|---|---|
| E1 | **Persona grid on ClarifyBench.** s in {0.3, 0.5, 0.8} and η in {0, 0.1, 0.2}, on the 21 paired tasks | Shows where each gate wins. Cached prompts make the cooperative half free. |
| E2 | **ravoi_eta** (η carried across requests from tool outcomes), voi and ravoi_voi | Already coded (R028, R029). This is the LLM version of the cross-session result. |
| E3 | **Paraphrased non-answers.** The user simulator rewrites the canned non-answer in its own words ("hmm, I'd have to check with my team") | Tests the reader on free-form non-answers, which is the main limitation reviewers will raise. |
| E4 | **Second backbone.** gpt-6-luna as the agent on the paired tasks | Checks that the effect is not specific to one model. |
| E5 | **Sandbox: N1 to N3** plus the frontier N4 | no Codex |

## Order
1. Container now: N1 to N4 (sandbox and offline), the T2 terse-user wrapper and its offline test, and the AskBench / OR-Clarify pipeline code.
2. Next Codex windows, in order: finish batch 3 (baseline and persona at n = 30, then ravoi_eta, voi, ravoi_voi); T2 question-sensitive subset; E1 persona grid; E3 paraphrased non-answers; E4 second backbone; T1 n = 40.
3. Paper: add N1 to N3 as a section ("asking differently, not only less"), Proposition 4 to the theory, and the new tables.

## Leniency rules for this round
- If N1 does not beat shared-s RA-VoI within one session, report it as a cross-session result (N3) or narrow it to the population where the question types differ.
- If cap-1 still ties on ClarifyBench, the claim becomes "RA-VoI matches the best fixed cap without tuning it, and does not drop needed questions with terse users" (T2), with the c-frontier (N4) showing where a fixed cap breaks.
