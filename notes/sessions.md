# Returning users: learning η from outcomes across sessions (R025)

Run: `python -I scripts/run_sessions.py` (~8 min CPU) → `experiments/sessions/sessions.csv` and `sessions.png`. Code: `src/rclarify/sessions.py`. Evaluation is exact: it propagates the distribution over count states (#answered, #null, #correct, #wrong), with no Monte Carlo.

**Setting.** This is the R021 sandbox (T = 3, conditional menu on). Each user has a persistent (s, η) and comes back for 6 sessions, with a fresh intent θ ~ b0 each time. After a session the executed answer reveals θ, as a ClarifyBench tool result or an OR-Clarify plan regret would. That tells the agent which earlier answers were wrong, so the posterior over (s, η) factorises in closed form and seeds the next session. The RA-VoI prior is the dev-selected one (m0 = 0.75, λ = 2, κ = 0.1). Nothing is re-tuned.

## Result: this fixes the η weakness from R024 and meets the sandbox anchor

| population | session 1 | 2 | 3 | 6 | nominal VoI | never ask | per-user oracle |
|---|---|---|---|---|---|---|---|
| TEST, carry s + η | 12.29 | 10.39 | 9.91 | **9.49** | 12.93 | 10.14 | 9.25 |
| TEST, carry s only | 12.29 | 11.17 | 10.86 | 10.82 | | | |
| TEST, no carry-over | 12.29 | 12.29 | 12.29 | 12.29 | | | |
| cooperative, carry s + η | 6.43 | 6.52 | 6.48 | **6.44** | 6.41 | 10.14 | 6.41 |
| high-η (all η = 0.2), carry s + η | 15.02 | 12.05 | 11.20 | **10.38** | 15.91 | 10.14 | 10.14 |

- **Anchor.** From session 2, RA-VoI with carry-over is **−19.6%** vs nominal VoI on TEST. Nominal is also the strongest baseline that meets the cooperative budget. By session 6 the gap is **−26.6%**, it is **6.4% below never-ask**, and it sits within 2.6% of the per-user oracle. Cooperative cost stays inside the 2% budget at every session (worst +1.7% at session 2, +0.5% at session 6).
- **High-η users.** RA-VoI goes from 15.02 to 10.38, close to the oracle's 10.14, which here means learning to stop asking. Nominal stays at 15.91.
- **Carrying η matters, not only s.** The s-only variant plateaus at 10.82 on TEST and 12.9 on high-η users. The remaining gain comes from detecting confident wrong answers.
- **The κ = 1 prior** starts safer (10.33 on TEST in session 1) but costs +13.7% on cooperative users. Carry-over shrinks that cost only slowly (7.09 at session 6), because cooperative users rarely give the agent a wrong answer to learn from. The κ = 0.1 prior plus carry-over is the better operating point.

## Framing for the paper
Within one dialogue, RA-VoI learns the answer propensity s from non-answers (Proposition 2). Across sessions, outcome feedback makes η identifiable, and that turns the method from "slightly better than nominal" (−4.9%) into the headline (−20 to −27%). ClarifyBench's multi-request tasks are a natural first test: tool results after each request carry the outcome signal. The gated agent (`src/rclarify/envs/ravoi_agent.py`) already carries s across requests, and carrying η needs a judgement of wrong vs right from execution feedback (next).
