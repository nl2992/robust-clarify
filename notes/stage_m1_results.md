# Milestone M0–M1 results: RA-VoI in the sandbox

Run: `python -I scripts/run_m1.py` (CPU, ~45 s). Output goes to `experiments/m1/*.csv` and the figure `experiments/m1/m1.png`. 29 tests pass.
Code: `src/rclarify/ravoi.py`. It implements `refine-logs/FINAL_PROPOSAL.md`:
- user model: answer propensity s ~ Beta, conditional error η on {0, .05, .15, .3}
- reader confusion C, with an exact ≤ (t+1)-component Beta mixture posterior
- planning: depth-2 receding-horizon lookahead (T = 3) over the shared menu (answer / conditional / abstain / ask)
- conditional answers: uniform burden c_cond·(|S|−1) charged on every intent (R016)

**Populations (persistent users, one (s, η) per dialogue):**

| population | s mix | η mix |
|---|---|---|
| dev | 0.95 / 0.6 / 0.15 at 50 / 20 / 30% | 0 / .1 / .25 at 60 / 25 / 15% |
| test (held out) | 0.95 / 0.5 / 0.2 at 40 / 30 / 30% | 0 / .15 / .3 at 50 / 30 / 20% |
| cooperative | s = 0.95, η = 0 | |

Everything selected on dev is frozen before test.

## Verification (M0)
| check | result |
|---|---|
| mixture posterior vs brute-force enumeration over (s grid × θ × η), perfect and noisy reader | match to 1e-4 (`tests/test_ravoi.py`) |
| RA-VoI with s, η fixed == `dp.Planner` with the equivalent channel | exact |
| RA-VoI's planning value == its Bayes risk over users drawn from its prior | within 0.5% (quadrature) |
| **Corollary 1** (one NULL flips ask → stop iff a/(a+b+1) ≤ τ < a/(a+b)), on 300 random problems with a depth-1 policy | **300/300 agree** (both the initial ask decision and the flip). 22 flips, **17 of them to a conditional answer** |

## Results (M1)

**C1, anchor, held-out test population, conditional menu on (R021 selection under the 2% cooperative budget):**

| policy | test cost | cooperative cost | questions | severe |
|---|---|---|---|---|
| nominal VoI (s = .9, η = 0) | 12.93 | 6.41 | 3.00 | 1.1% |
| fixed channel, dev-selected under the budget | 12.93 (selects nominal) | 6.41 | 3.00 | 1.1% |
| **RA-VoI, dev-selected** (m0 = .75, λ = 2, κ = .1) | **12.29 (−4.9%)** | **6.44 (+0.4%)** | 2.54 | 0.9% |
| RA-VoI, exact depth 3 | 12.29 | 6.44 | 2.54 | 0.9% |
| per-user oracle | 9.25 | 6.41 | 1.08 | 0.0% |

Without the conditional menu: RA-VoI 13.97 vs nominal 14.35 (**−2.6%**), cooperative +0.1%. Depth-2 lookahead matches exact depth-3 here.

**Cooperative-vs-population trade-off (Pareto, all 64 RA-VoI and 32 fixed settings):** the RA-VoI frontier lies on or below the fixed-channel frontier everywhere. At about the same cooperative cost (6.8 vs 6.9), RA-VoI reaches 11.10 vs 11.88 for the best fixed channel (**−6.5%**). Relaxing the cooperative budget lets RA-VoI go down to 10.33 (−20% vs nominal) at +14% cooperative cost.

**R018, mechanism gate: adaptation gain vs heterogeneity of s (mean fixed at 0.6):**

| spread of s | RA-VoI vs best fixed channel *in hindsight* | vs update-off | share of fixed→oracle gap recovered |
|---|---|---|---|
| none (all 0.6) | 0.0% | 0.0% | — |
| 0.45 / 0.75 | −0.4% | −0.4% | 9% |
| 0.3 / 0.9 | −3.0% | −3.0% | 28% |
| 0.15 / 0.95 | −4.0% | −5.2% | 29% |

This is the predicted signature: no gain when users are homogeneous, and a gain that grows with heterogeneity. The fixed comparator here is tuned on the evaluation population itself, so it's an upper bound for fixed policies.

**R019, 2×2 adaptation × conditional menu** (test-like s mix, η homogeneous):

| η | adaptive gain, menu on | adaptive gain, menu off | conditional-menu gain (adaptive) |
|---|---|---|---|
| 0 | 4.0% | 1.8% | 15% |
| 0.1 | 5.1% | 2.6% | 12% |
| 0.2 | 5.5% | 3.1% | 10% |

**The two are complementary.** Adaptation is worth about twice as much when a conditional answer is available, because the history-driven switch has somewhere to go. The gain also grows with η.

**R016: A5 rerun under the uniform burden.** With c_cond = 3 the conditional answer is strong enough that "never ask, always answer conditionally" costs 10.14 on test (better than nominal VoI's 12.93) but 10.14 on cooperative users (+58%). The cooperative constraint is what keeps the menu honest.

## Status against the go/no-go gate and anchor
- **Mechanism (gate R018 / R019 / R020): passed.** Adaptation beats update-off and the best fixed channel, more so with heterogeneity and with the conditional menu. The switch is predicted exactly by Corollary 1 and mostly lands on conditional answers.
- **Cooperative non-inferiority: met** (+0.4% vs the 2% budget). It needed an optimistic prior mean (m0 = .75 rather than the dev mean .64) and a shrunk η prior (κ = .1). Both are selected on dev, not test.
- **Anchor ≥ 10% vs the strongest baseline: not yet met under the 2% budget** (−4.9% sandbox). Ways to close it, in order:
  1. **Make η learnable.** With 3 independent yes/no questions every answer pattern is consistent, so η can never be detected, and the agent pays for η-uncertainty on everyone. Real clarifiers can ask confirmation or redundant questions, and ClarifyBench tool calls give execution feedback. First try (`RCLARIFY_PARITY=1 python -I scripts/run_m1.py`): adding a parity question changes nothing at T = 3, because the planner never spends one of its three turns on it. Next: T = 4, or confirm-before-commit as part of the terminal action.
  2. **Benchmark populations are more heterogeneous** than this one (Ask2Decide: 43% of human replies withhold the fact). R018 shows the gain rises with Var(s).
  3. **Report the Pareto frontier as the headline**, with the 2% point as one operating point. This is a fair framing because the frontier dominance holds at every budget.

## Tracker updates
R013, R015, R014, R016, R017, R018, R019, R020 and R021 are done (see `refine-logs/EXPERIMENT_TRACKER.md`). Next: the confirmation-question variant (new R023), then M2 on ClarifyBench_A (R008).

## R023: closing the anchor gap (`RCLARIFY_HORIZON=4` / `RCLARIFY_CONFIRM=1 python -I scripts/run_m1.py`)

| variant | nominal VoI test cost (coop) | RA-VoI dev-selected test cost (coop) | gain vs strongest *feasible* baseline | coop vs nominal |
|---|---|---|---|---|
| T = 3 (above) | 12.93 (6.41) | 12.29 (6.44) | −4.9% | +0.4% |
| **T = 4 question budget** | 13.88 (6.33) | **12.29 (6.43)** | **−11.5%** | **+1.7%** |
| T = 4, conditional menu off | 15.03 (6.37) | 13.96 (6.49) | −7.1% | +2.0% (at the budget edge) |
| T = 3 + "did you mean X?" confirmation questions, depth 2 | 12.15 (5.51) | 11.55 (5.60) | −4.9% | +1.6% |
| same, exact depth 3 | 12.15 (5.51) | 11.20 (5.19) | −7.8% | −5.9% |

- **With a 4-question budget the anchor is met in the sandbox:** −11.5% vs the strongest baseline that meets the cooperative budget, with cooperative users +1.7% (≤ 2%). The reason is the paper's mechanism. Nominal VoI spends its extra turn on unreliable users (3.6 questions on average, up from 3.0), while RA-VoI stops and answers conditionally (2.6 questions).
- "Strongest feasible baseline": update-off (11.44) and never-ask (10.14) are cheaper on the test population but cost +13% and +60% on cooperative users, so they fail the same budget. At equal cooperative cost the Pareto frontier still favours RA-VoI (e.g. 12.37 for the best fixed channel at 6.88 vs 11.11 for RA-VoI at 6.79).
- Confirmation questions help everyone (lower cooperative cost) and the exact-depth planner exploits them best (−7.8%). The depth-2 truncation leaves value on the table when the question set is large, which is a good ablation for the paper.
- **Caveat for the write-up:** the gain depends on the question budget and on how heterogeneous the users are (R018). Report both axes rather than one number.
