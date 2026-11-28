# Experiment Plan

**Problem:** VoI/EVPI clarifiers assume a cooperative reply model, so they over-ask when users give non-answers or wrong answers. Max–min robustness and minimax regret both collapse toward never-ask.
**Method Thesis:** Treat each reply, including a non-answer, as evidence about the value of further interaction. Choose among ask / answer / conditional answer / abstain by Bayesian lookahead over (intent, answer propensity s, conditional error η).
**Date:** 2026-11-28 (updated after review round 3)
**Grounded in:** `FINAL_PROPOSAL.md`, `round-3-review.md`, `notes/stage_a_results.md`

## Claim Map
| Claim | Why it matters | Minimum convincing evidence | Blocks |
|---|---|---|---|
| C1: lower decision cost under persistent unreliable users (μ ∈ {0, .1, .2}); 2% cooperative constraint met; not via more asking or abstaining | the anchor | ≥10% vs the strongest of nominal / SAGE / ClarifyAgent; better than the frozen dev-selected fixed channel; paired-bootstrap CI; cost decomposition | B1, B3 |
| C2: the gain comes from history-dependent communication decisions | the dominant contribution; rules out "a tuned constant would do" | adaptive < update-off and < dev-selected fixed; 2×2 with the conditional menu; switch diagnostic at matched post-NULL histories | B2 |

## Paper Storyline
- **Main paper:** over-asking and the robustness collapse (Stage A A1/A3, already in hand); C1 on the sandbox plus ClarifyBench_A plus one text-answer environment; C2 (2×2 and switch diagnostic).
- **Appendix:** regret diagnostic; path-dependent burden; reader gold-label ablation; extra backbones; E4 intent-prior stress.
- **Cut:** RC-5 calibration; multi-step robust DP as a headline; RL baselines retrained by us; decay/impatience.

## Experiment Blocks
### B0: Specification implemented (CPU, MUST)
- Implement joint η inference plus the general-reader mixture W_{t,k}(θ,η)·Beta(s) in `adaptive.py`, and EM/marginal-likelihood prior fitting.
- Use the uniform conditional burden everywhere and depth min(2, T−t) for every policy.
- **Tests:** brute-force enumeration on a tiny problem (predictive probabilities and Bayes value, to 1e-9); Lemma A under a perfect gate; the update-off control equals adaptive at H=1.
- **Clean-up:** remove the robust-exactness paragraph from `dp.py`; add the convexity withdrawal and the A5 caveat to `notes/stage_a_results.md`.

### B1: Main anchor result (MUST)
- **Data:**
  - Sandbox (exact H=T=3 reference).
  - ClarifyBench_A (214 tasks, programmatic scoring), with the simulator wrapped by the (s, η) channel.
  - One text-answer environment (AskBench or OR-Clarify, after a local HF fetch).
  - One held-out persona family (RegretBench), not used for fitting.
- **Systems:** never-ask; nominal VoI; SAGE EVPI; ClarifyAgent; max–min; dev-selected fixed full channel (frozen); update-off; **RA-VoI**; oracle-(s, η).
- **Selection:** λ (prior strength) and the fixed comparator are both chosen on dev under C_coop ≤ 1.02·C_coop(nominal), then frozen.
- **Metrics:** decision cost first; then success, questions per task, abstain rate, conditional rate, severe-failure rate.
- **Success:** C1 thresholds.
- **Failure interpretation:** if adaptive ≈ dev-selected fixed, the result narrows to "noise-aware VoI plus conditional answers". Label it as a revised claim; do not drop the direction.
- **Target:** Table 1 and Fig 2.

### B2: Mechanism (MUST)
- **(a)** Adaptive vs update-off (s frozen; η and θ updated) vs dev-selected fixed vs oracle, with population heterogeneity Var(s) swept at a fixed mean.
- **(b)** A 2×2 of {adaptive, fixed} × {conditional menu on, off} at μ ∈ {0, .1, .2}. Report where adaptation adds value on top of conditional answers and where they substitute for each other.
- **(c)** Switch diagnostic: the rate of ask → conditional switches after a NULL, adaptive vs update-off, at matched post-NULL history and budget, excluding forced stops. Compare it with Corollary 1's controlled one-step prediction.
- **Target:** Fig 3 and Table 2.

### B3: Conditional execution validity (MUST)
- **Text-answer environment:** the judge scores only the branch matching the user's intent; the burden is c_cond·(k−1).
- **ClarifyBench:** the branch-selection turn passes through K, with its cost and errors charged. If it is not implementable, ClarifyBench runs B1/B2(a) only.
- **Rerun A5** under the uniform burden.
- **Check:** the scorer never reads hidden intent to choose a branch (code review plus a unit test).

### B4: Reader necessity (NICE)
LLM reader + C vs a regex NULL detector vs no confusion model (reader output taken as truth).

### B5: Breadth (NICE, gated on M3)
Two more backbones; ClarifyMT personas.

## Run Order and Milestones
| Milestone | Goal | Runs | Decision gate | Cost | Risk |
|---|---|---|---|---|---|
| M0 | spec implemented | B0 | enumeration tests green | CPU, 2–3 days | mixture bookkeeping → keep ≤ 4 components, 8 intents |
| M1 | sandbox mechanism | B2(a,b,c) sandbox, rerun A5 | adaptive < update-off and < dev-selected fixed at μ ∈ {0, .1}; the conditional effect is characterised | CPU, ~2 days | conditional answers absorb the gain → report the region; reframe C2 as the interaction effect |
| M2 | baselines on ClarifyBench_A | never-ask, nominal, SAGE, ClarifyAgent | reproduce one SAGE number | ~4k calls | adapter quality |
| M3 | method on ClarifyBench_A plus the text environment | B1, B2(a), B3 | C1 on ClarifyBench; the conditional pilot is valid | ~9k calls | HF fetch is local only; execution contract |
| M4 | breadth | B4, B5, held-out personas | — | ~20–40k calls | API budget |

## Compute and Data Budget
- **GPU:** 0.
- **API:** ~13k calls up to M3.
- **Data:** HF data for AskBench/OR-Clarify must be fetched locally (`uv run python -I scripts/fetch_data.py`); RegretBench personas come from GitHub.
- **Human evaluation:** none.
- **Biggest bottleneck:** a legitimate conditional execution on tool-use tasks.

## Risks and Mitigations
- **Cooperative constraint unmet.** Report the smallest attainable margin and label the anchor criterion as unmet; the frontier is still informative.
- **Novelty read as an assembly.** Credit BALAF/BA-POMDP; the evidence for C2 (communication-action change) is the contribution.
- **Simulator-only evidence.** Use held-out persona families and Ask2Decide-grounded (s, η) ranges.

## Final Checklist
- [x] Main paper tables are covered (B1, B2, B3)
- [x] Novelty is isolated (update-off, dev-selected fixed, 2×2)
- [x] Simplicity is defended (one policy, one menu; regret kept as a diagnostic)
- [x] Frontier role is limited to the reader (B4)
- [x] Must-run and nice-to-have runs are separated
