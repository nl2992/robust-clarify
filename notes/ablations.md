# Sandbox ablations (R024)

Run: `python -I scripts/run_ablations.py` (~17 s) → `experiments/ablations/ablations.csv` and `ablations.png`. The η sweep with confirmation questions is `python -I scripts/run_eta_confirm.py` (~6 s).

RA-VoI is the R021 dev-selected setting (m0 = 0.75, λ = 2, κ = 0.1, depth 2, conditional menu on, T = 3) unless the axis changes it. Costs are on the held-out TEST population. "Coop" is the cost on cooperative users (s = 0.95, η = 0), where the budget is 1.02 × nominal = 6.54. Nominal VoI scores 12.93 test / 6.41 coop, and the per-user oracle 9.25 / 6.41.

## What holds up
| axis | finding |
|---|---|
| **question budget T** | **RA-VoI is flat in T and nominal is not.** RA-VoI costs 12.29 at T = 3, 4 and 5. Nominal goes 12.93 → 13.88 → 14.68, so RA-VoI is **−16.3% vs nominal at T = 5** with coop +1.8%. This is Proposition 2 at work (`notes/theory.md`): wasted questions are set by the prior and τ, not by the horizon. At T = 2 they are close (10.87 vs 11.25). |
| **lookahead depth** | Depth 2 equals exact depth 3 (12.293 both), so the receding-horizon approximation costs nothing here. Depth 1 trades coop for test (11.50 / 6.93). |
| **agent η grid** | Insensitive. Fine, coarse {0, .3}, wide {0, …, .5} and η = 0 only all land within 0.05 (12.29–12.34). The grid choice is not a tuning knob that needs defending. |
| **share of cooperative users** | RA-VoI beats nominal at every mix (−7.8% at 20% cooperative, −2.6% at 80%), and the gain is largest when unreliable users dominate. |
| **reader noise, agent models it** | Modelling the reader confusion pays: at 5% misreads RA-VoI goes 12.54 → 11.22 and beats update-off (11.47). At 10% it is 11.32 vs 11.76. The cost is on cooperative users (7.25 vs 6.90 at 5%), so the reader should be measured, not guessed (R011). |
| **reader noise, agent assumes perfect** | Graceful. Every planner degrades by about the same amount, and RA-VoI stays 5–7% below nominal at 5–20% misreads. |

## What does not, and the fix
- **Confident wrong answers (η) cannot be learned inside a 3-turn dialogue.** With all users at η ≥ 0.2, never-ask is the oracle policy (10.14), and RA-VoI pays 15.0 at η = 0.2 and 19.0 at η = 0.4. Nominal is worse still, 15.9 and 20.1. Adding confirmation questions does not change this: with κ = 0.1 the planner still trusts answers. A full η prior (κ = 1) makes RA-VoI much safer (13.5 vs 18.8 at η = 0.4) but costs +13% on cooperative users, which breaks the 2% budget.
- **Prior mean m0 is the main operating-point knob.** m0 = 0.5 gives test 10.49 but coop 7.18. m0 ≥ 0.75 gives 12.29 / 6.44. This is the Pareto trade-off already reported in `notes/stage_m1_results.md`, so the paper should show the frontier rather than a single point.

**Resolution (next, R025).** η has to come from outside the dialogue. Two cheap sources that real systems have: (i) **outcome feedback across sessions**. After an episode the executed answer reveals θ (ClarifyBench tool results, OR-Clarify plan regret), which makes η identifiable for a returning user. (ii) **Population calibration** of η from labelled replies, which A2a showed closes the gap with about 50 replies. The claim to make is narrow and defensible: RA-VoI fixes the over-asking that comes from non-answers within a dialogue (s), and η-robustness comes from cross-session evidence, which is cheap where tools execute.
