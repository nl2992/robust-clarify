# Question-dependent answerability: learning how to ask, not only whether (R031)

Code: `src/rclarify/answerability.py`. Runs:
- `python scripts/run_answerability.py` (about 5 s) → `experiments/answerability/answerability.csv`
- `python scripts/run_answerability_sessions.py` (about 12 min) → `experiments/answerability/sessions.csv`
- `python scripts/check_prop4.py` → `experiments/theory/p4_switch.csv`

## Idea
RA-VoI treats the answer propensity s as a property of the user. Real users answer some kinds of questions and not others: they can say yes or no to "a file or a folder?" but cannot answer "what exactly do you need?". Each question now belongs to a group g, and a user has a propensity vector u = (s_1, ..., s_G). The agent keeps an exact belief over (u, θ, η), with u on a grid {0.1, 0.3, 0.5, 0.7, 0.9, 0.97} per group. A non-answer to an open question lowers the belief for open questions, and the agent can switch to yes/no questions instead of stopping.

## Setting
- Sandbox as in R021 (8 intents, losses 20 / 60, abstain 15, conditional burden 3, T = 3), plus one **open question** with 4 labels that resolves bits 0 and 1 at once (cost 2). The three yes/no questions form the second group.
- User types (s_open, s_yes/no). DEV: (0.95, 0.95) 50%, (0.2, 0.85) 20%, (0.15, 0.15) 30%. TEST: (0.95, 0.95) 40%, (0.15, 0.9) 30%, (0.2, 0.2) 30%. η mixes as in R021.
- Priors are **calibrated on DEV** (types snapped to the grid, 20% uniform smoothing). The shared-s agent gets the same data collapsed to one s per user, so the comparison isolates the user model. η prior κ = 0.1 as before. Depth 2.

## Results
**Single session** (decision cost, lower is better):

| population | nominal VoI | never ask | RA-VoI shared s | RA-VoI grouped u | oracle |
|---|---|---|---|---|---|
| TEST | 11.38 | 10.14 | **9.87** | 10.35 | 7.87 |
| closed-only users (0.15, 0.9) | 13.57 | 10.14 | 11.45 | **10.73** | 8.32 |
| TEST with no group difference | 10.43 | 10.14 | **9.35** | 10.29 | 7.85 |
| cooperative | 4.22 | 10.14 | 4.74 | **4.40** | 4.22 |

Within one dialogue the grouped model helps the users it targets (−6.2% on closed-only users, −7.3% on cooperative users) but costs more on the mixed population (+4.8%). Telling a closed-only user from a disengaged one costs a turn, and with T = 3 that turn is expensive.

**Returning users, carrying (u, η) across sessions** (cost by session):

| population | policy | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| TEST | carry shared s + η | 9.87 | 9.38 | 9.03 | 8.86 |
| TEST | carry grouped u only | 10.35 | 9.97 | 9.84 | 9.83 |
| TEST | **carry grouped u + η (Ours)** | 10.35 | 9.39 | 8.80 | **8.50 (−4.0%)** |
| closed-only | carry shared s + η | 11.45 | 10.58 | 10.38 | 10.30 |
| closed-only | **carry grouped u + η** | 10.73 | 10.74 | 9.78 | **9.33 (−9.4%)** |
| TEST, no group difference | carry shared s + η | 9.35 | 9.09 | 8.76 | 8.60 |
| TEST, no group difference | carry grouped u + η | 10.29 | 9.20 | 8.83 | 8.64 (+0.5%) |
| cooperative | carry shared s + η | 4.74 | 4.57 | 4.56 | 4.54 |
| cooperative | carry grouped u + η | 4.40 | 4.44 | 4.42 | **4.42 (−2.6%)** |

(Percentages are session 4, grouped vs shared.) Nominal VoI costs 11.38 on TEST, so by session 4 grouped RA-VoI is 25% below it, and 8% above the per-user oracle (7.87).

## Reading
- **Learning how to ask pays across sessions.** From session 3 the grouped agent beats the shared-s agent on TEST (8.80 vs 9.03), and by session 4 it is 4.0% lower. On users who answer only yes/no questions the gap is 9.4%. When question types do not matter, the grouped model costs +0.5% by session 4, which is the price of the extra flexibility.
- **Carrying u without η backfires** on closed-only users (10.73 → 11.26). Once the agent learns that the user answers yes/no questions it relies on those answers, and with η up to 0.3 some are wrong. Carrying η as well fixes this (9.33). This matches the R025 lesson: s and η have to be learned together.
- **Within one session** the grouped model is not better on the mixed population. The paper should claim the cross-session result and the targeted-population result, not a single-session win.

## Proposition 4 check (200 random problems, depth 1)
- (a) VoI(q) = E[s_g(q)] G_q holds per question to 4.9e-15 (200/200).
- (b) With independent groups, a NULL on the open question leaves E[s_yes/no] unchanged, and every yes/no question that was worth asking stays worth asking (200/200).
- (c) In 111 problems both agents open with the open question. In 5 of them the grouped agent switches to a yes/no question after a NULL while the shared-s agent stops. Switching mostly happens at depth 2 and across sessions, not in the one-step policy.

## Budget ablation, single session (T = 4)
`T=4 python scripts/run_answerability.py` → `experiments/answerability/answerability_T4.csv`.

| population | nominal VoI | shared s | grouped u | oracle |
|---|---|---|---|---|
| TEST | 12.02 | **9.87** | 10.59 | 7.85 |
| closed-only | 14.50 | 11.45 | **11.42** | 8.24 |
| no group difference | 10.98 | **9.35** | 10.35 | 7.81 |
| cooperative | 4.21 | 4.74 | **4.38** | 4.21 |

A larger budget does not rescue the grouped model within one session. It probes more (2.20 questions on TEST against 2.15 at T = 3) and costs a little more (10.59 against 10.35), while the shared-s agent is flat in T, as Proposition 2 predicts. Nominal VoI gets worse with T (11.38 → 12.02). This supports the narrower claim: question-dependent answerability is a cross-session result, plus a gain on cooperative users (−7.6% against shared s here).

## Six sessions
The 6-session run (`SESSIONS=6`) was split in two because the full run exceeds the container's time limit: `experiments/answerability/sessions_part1.csv` (TEST and closed-only, parsed from the run log) and `sessions_part2.csv` (the other two populations, without the slow u-only variant), merged into `sessions.csv`.

| population | shared s + η, S6 | grouped u + η, S6 | change |
|---|---|---|---|
| TEST | 8.68 | **8.25** | −4.9% |
| closed-only | 10.24 | **8.97** | −12.4% |
| no group difference | **8.43** | 8.46 | +0.4% |
| cooperative | 4.53 | **4.42** | −2.4% |

On TEST, grouped RA-VoI at session 6 is 27.5% below nominal VoI (11.38) and 4.9% above the per-user oracle (7.87). The gap to shared s keeps widening with sessions (−4.0% at S4, −4.9% at S6), and the price when question types do not differ stays below 0.5%.
