# Round 3 Refinement (final round; not re-reviewed)

The Problem Anchor is identical to `round-2-refinement.md` and is copied into `FINAL_PROPOSAL.md`.

## Anchor Check
- The reviewer reported no problem drift. It flagged one *claim expansion*: "Pareto dominance" in W8. That is reverted to the anchor's own cooperative non-inferiority criterion.
- Misleading replies stay in the completed method. Until joint η inference is implemented, the text says "proposed model", and the existing erasure-only evidence is labelled as such.

## Simplicity Check
No component is added. The round's changes are corrections to claims, the control definition, prior fitting, and an evaluation contract.

## Weakness → Resolution Log (round 3)
| # | Raised by reviewer (priority) | Resolution | Type |
|---|---|---|---|
| R3-1 | Fit priors through the latent-status likelihood, not hard "reader-corrected counts" (W1 follow-up) | Priors (a₀, b₀, π(η)) are fit by EM / marginal likelihood using the same mixture likelihood s·A_r + (1−s)·N_r. W_{t,k}(θ,η) is kept as a joint table over (component, θ, η) and normalised jointly. | method correction |
| R3-2 | "Implemented model" overstates the current erasure-only code (W2) | The text now says "proposed model". Joint η plus the reader mixture are tracker items R013 and R015, with a brute-force enumeration test. | wording + plan |
| R3-3 | Use lookahead depth min(2, T−t) consistently (W3) | Adopted for every compared policy. The exact H = T = 3 sandbox reference is kept. | spec |
| R3-4 | The update-off control should freeze only s-learning and keep η inference (W5) | Adopted. Update-off = same prior, s frozen at its prior, η and θ updated as usual. | control definition |
| R3-5 | **Conditional execution contract (CRITICAL, F3):** who picks the branch, and with what information? The scorer must not use hidden intent. | **Contract:** a conditional answer is a single response containing explicit branches ("If you meant X: …; if Y: …"). (i) In *text-answer* environments (AskBench-style QA, OR-Clarify explanations), the user reads their branch. The cost is the burden c_cond·(k−1) on all intents, and the judge scores only the branch matching the user's intent, exactly as a user would. (ii) In *tool-execution* environments (ClarifyBench), execution needs a selection. Branch selection is modelled as one extra user turn that passes **through the same reply channel K** (so it can be NULL or wrong). Its cost and errors are charged, and the agent executes the selected tool call. The scorer never inspects hidden intent to choose a branch. (iii) If (ii) proves too awkward to implement on ClarifyBench, ClarifyBench hosts only the adaptation comparison and the conditional-response pilot moves to the text-answer environment. | evaluation contract |
| R3-6 | A5's 28–63% savings were measured under the old path-dependent burden | Rerun A5 under the uniform burden (tracker R016). Until then, the proposal cites A5 as "under the previous conditional-cost model". | narrowed claim + rerun |
| R3-7 | Pareto dominance is unnecessary and generally unachievable (W8, IMPORTANT) | Replaced by constrained selection on dev: min_λ C_pop(π_λ) s.t. C_coop(π_λ) ≤ 1.02·C_coop(π_ref), with π_ref = nominal VoI (predeclared). The best fixed comparator is selected under the same constraint, and both are frozen. Frontiers are reported. If no λ meets the constraint, the smallest attainable margin is reported, labelled as an unmet anchor criterion. | reframed claim |
| R3-8 | Corollary 1 must account for multiple questions and the budget (W10) | Restated with τ = min_{q: G_q>0} c(q)/G_q, as a controlled one-step result (same (θ, η)-belief and menu, perfect NULL gate, another question still permitted). The H=2 diagnostic compares adaptive vs update-off at the *same post-NULL history and remaining budget*, excluding budget-forced stops. The corollary is explanatory structure, not an exact predictor. | correction |
| R3-9 | Source and notes cleanup (W11) | Tracker R014: remove the robust-exactness paragraph from `dp.py`. Tracker R017: add to `notes/stage_a_results.md` the withdrawn convexity claim and the A5 cost-model caveat. No code or notes edits were made in this run, which was limited to refine-logs. | plan |

## Revised Proposal
The revised proposal is in `FINAL_PROPOSAL.md`. It is the round-2 proposal with R3-1 to R3-8 applied.
