# Refinement Report
**Problem:** robust clarification under an unreliable user-reply channel (ACL 2027, Paper 4)
**Date:** 2026-11-28
**Rounds:** 3 / 3, all with gpt-6.1-sol (xhigh) in one Codex thread
**Score evolution:** 5.5 → 6.95 → 7.75
**Final verdict:** REVISE. Per the reviewer, READY requires implementation plus results, not further specification.
**Framing guidance:** hkustdial `tech-paper-template` and `idea-evaluator` (`hkustdial-framing.md`), with an idea-evaluator cross-check requested in every review round.

## Output Files
- `hkustdial-framing.md`
- Rounds:
  - `round-0-initial-proposal.md`
  - `round-1-review.md` / `round-1-refinement.md`
  - `round-2-review.md` / `round-2-refinement.md`
  - `round-3-review.md` / `round-3-refinement.md`
- Summaries: `FINAL_PROPOSAL.md`, `REVIEW_SUMMARY.md`, `score-history.md`, `EXPERIMENT_PLAN.md`, `EXPERIMENT_TRACKER.md`, `PIPELINE_SUMMARY.md`, `MANIFEST.md`
- Reviewer prompts: `codex_round_{1,2,3}_review_bundle.md`
- State and logs: `REFINE_STATE.json`, `.round{1,2,3}_log.txt`

## Score Evolution
| Round | PF | MS | CQ | FL | Feas | VF | VR | Overall | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 8 | 4 | 4 | 8 | 6 | 6 | 4 | 5.5 | REVISE |
| 2 | 9 | 6 | 6 | 8 | 8 | 6 | 6 | 6.95 | REVISE |
| 3 | 9 | 8 | 7 | 8 | 8 | 7 | 6 | 7.75 | REVISE |

## Final Proposal Snapshot
- **RA-VoI:** a clarifier that treats each reply, including a non-answer, as evidence about the value of further interaction.
- **Joint belief** over intent θ, answer propensity s (Beta, per user) and conditional error η (grid), with a ≤ (t+1)-component Beta mixture under general reader confusion.
- **One action menu:** ask / answer / conditional answer / abstain, with a uniform conditional burden and a legitimate execution contract.
- **Planning:** truncated Bayesian lookahead, depth min(2, T−t), T=3. Priors are fit by EM; prior strength is selected under a 2% cooperative constraint.
- **Headline mechanism:** a history-driven ask→conditional switch. It is explained by Lemma A and Corollary 1, and tested against update-off, a dev-selected fixed channel, and a 2×2 with the conditional menu.

## Method Evolution Highlights
1. The four-method RC ladder became one decision rule (hkustdial framing, confirmed in round 1).
2. The (ρ, μ) split was replaced by the identifiable (s, η) model with an exact mixture posterior (rounds 1–2).
3. The contribution moved from the inference machinery (credited to BALAF / BA-POMDP) to the communication decision: when reply history should stop questioning and trigger a conditional answer (rounds 2–3).

## Every Raised Negative and How It Was Resolved
Following the owner's instruction, each weakness was resolved, reframed, or scoped, not used to abandon the direction.

| Round | Negative raised | Resolution | Status after round 3 |
|---|---|---|---|
| 0 (hkustdial) | RC-2..RC-5 is contribution sprawl | collapsed to one method | resolved |
| 0 (hkustdial) | Max–min robust DP is refuted by sandbox data (F2) | recast as a *finding* (the collapse) motivating the method | resolved |
| 1 | NULLs identify s=ρ+μ, not ρ; Beta priors allow ρ+μ>1 | (s, η) parameterisation | resolved |
| 1 | Marginal-product belief and E_K[VoI] are incoherent (counterexample) | one joint belief, exact predictive lookahead | resolved |
| 1 | Minimax regret can also choose never-ask; the hedge was unspecified | regret demoted to a stated diagnostic; non-collapse claims deleted | resolved |
| 1 | Collapse / factorisation / over-asking claims overstated; impatience breaks count sufficiency | narrowed to Lemma A/B and a remark; decay removed from the main method | resolved |
| 1 | `dp.py` rectangular recursion not exact (5.86 < 6.5) | labelled a heuristic (Stage A); docstring clean-up R014 | resolved in Stage A; R014 open |
| 1 | `band()` misses vertices; `MixtureChannel` mixes per turn | fixed / documented in Stage A | resolved |
| 1 | No equally informed fixed full-channel baseline | mandatory comparator | resolved (strengthened in round 2) |
| 1 | Budget too large (~144k calls) | 1 env + 1 backbone first, ~9–13k calls | resolved |
| 1 | Novelty = BA-POMDP + minimax regret assembly (F1) | contribution re-centred on the communication decision (rounds 2–3) | design resolved; empirical proof pending |
| 2 | Reader confusion breaks the factorisation | (t+1)-component Beta mixture; factorised form kept as the ideal-gate case | resolved mathematically (reviewer-verified) |
| 2 | Joint η not implemented | scoped as "proposed model"; R013 | pending implementation |
| 2 | Lookahead depth vs budget unspecified | min(2, T−t), T=3, exact reference; claim = truncated lookahead | resolved |
| 2 | BALAF already uses the abstention/hypothesis decomposition | credited; novelty claim moved to communication decisions | resolved (positioning) |
| 2 | Fixed comparator too weak (gain 9.5% vs mean, only 3.6% vs ρ=0.44 constant) | dev-selected frozen fixed channel + update-off control; all comparators reported | design resolved; results pending |
| 2 | Adaptation and conditional answers never tested together | 2×2 under μ>0, reporting complementary and substitutive regions | design resolved; results pending |
| 2 | Conditional burden path-dependent (correct fallback free) | uniform burden; old version as ablation; A5 rerun (R016) | resolved in spec |
| 2 | Cooperative +3.5% > 2% margin | dev-selected prior strength under the constraint (round-3 form) | design resolved; constraint not yet met |
| 2 | Lemma A threshold used s=1 and overstated scope | s_nom·G_nom, one-step / per-question, stopping via max_q | resolved |
| 2 | Stale numbers; convexity claim violated at ρ̂=0.75 | Stage A numbers only; convexity withdrawn (notes fix R017) | resolved in proposal; R017 open |
| 3 | Conditional execution contract: who selects the branch? (CRITICAL, F3) | text envs: the user reads their branch; tool envs: a selection turn through K with cost and errors charged; the scorer never uses hidden intent; fallback to a text env for the conditional pilot | resolved in spec; unvalidated |
| 3 | Pareto dominance is claim expansion | reverted to constrained 2% non-inferiority selection | resolved |
| 3 | Corollary 1 ignores multiple questions and budget | τ = min_q c/G_q; controlled one-step; matched-history diagnostic excluding forced stops | resolved |
| 3 | Prior fit on hard "corrected counts" is not exact | EM / marginal likelihood under the mixture | resolved |
| 3 | Update-off should freeze only s | adopted | resolved |
| 3 | A5 savings under the old cost model | cited with a caveat; rerun R016 | pending rerun |

## Pushback / Drift Log
| Round | Reviewer said | Author response | Outcome |
|---|---|---|---|
| 1 | truthful-or-NULL-only would be scope reduction | kept η in the method | accepted |
| 3 | Pareto dominance is claim expansion | reverted | accepted |

No reviewer suggestion was rejected. All of them simplified or tightened the method.

## Remaining Weaknesses
1. General-reader and η inference are not implemented (R013, R015).
2. Conditional execution on tool tasks is unvalidated (R022).
3. The cooperative constraint is not yet met in the sandbox (+3.5%).
4. The anchor's ≥10%-vs-strongest-baseline and three-environment criteria have no benchmark evidence yet.

## Next Steps
Run M0 → M1 in `EXPERIMENT_PLAN.md` (sandbox, CPU), then M2/M3 on ClarifyBench_A and one text-answer environment. After M1 or M3, re-run `/research-review` or `/auto-review-loop` with the new results.
