# Review Summary
**Problem:** robust clarification policy for LLMs when both the intent belief and the user-reply model are unreliable
**Initial approach:** the RC-2..RC-5 ladder in PLAN.md
**Date:** 2026-11-28
**Rounds:** 3 / 3
**Final score:** 7.75 / 10 (round 3)
**Final verdict:** REVISE. The reviewer says READY now depends on results, not specification.
**Reviewer:** gpt-6.1-sol, reasoning effort xhigh, via `codex exec` (direct CLI; the Codex MCP server is not registered for Claude Code). All three rounds ran in one thread (codex session 01a220c9-b36f-71a0-94b8-c1de73785d6a).

## Problem Anchor
See `FINAL_PROPOSAL.md` (verbatim across rounds).

## Round-by-Round Resolution Log
| Round | Main reviewer concerns | What changed | Solved? | Remaining risk |
|---|---|---|---|---|
| 1 (5.5) | wrong (ρ, μ) identifiability; incoherent belief / E[VoI]; regret can also collapse; dp.py not exact; per-turn mixtures; no fixed full-channel control; novelty = assembly | (s, η) channel; one exact Bayes rule; regret → ablation; lemmas narrowed; persistent users; fixed-channel control; reader confusion; budget 144k → 9k | yes (confirmed in round 2) | novelty |
| 2 (6.95) | reader confusion breaks factorisation; η not implemented; H vs T; BALAF predecessor; weak fixed comparator (gain only 3.6% vs a better constant); adaptation × conditional untested; conditional burden path-dependent; cooperative +3.5%; Lemma A threshold | Beta-mixture posterior; contribution reframed to communication decisions + ask→conditional switch; dev-selected fixed + update-off; 2×2 with the conditional menu; uniform burden; prior strength by dev selection; thresholds corrected | mostly (round-3 audit: 8 resolved in spec, W8 not, W7 partial) | conditional execution, cooperative constraint |
| 3 (7.75) | conditional execution contract (CRITICAL); Pareto dominance is claim expansion; Corollary 1 must account for multiple questions and budget; prior fit under latent status; update-off must keep η inference; A5 under the old cost model | execution contract (text: user reads own branch; tools: selection turn through K); constrained 2% selection; τ-based controlled corollary with a matched-history diagnostic; EM fit; A5 rerun planned | in spec (not re-reviewed) | all remaining items need implementation and results |

## Final Status
- **Anchor:** preserved in all 3 rounds. The one claim expansion (Pareto dominance) was reverted.
- **Focus:** tight. One Bayesian policy and one shared action menu; no added modules.
- **Modernity:** appropriate. The LLM serves as reader / interpreter, with exact CPU planning.
- **Strongest parts:** the contribution is clear and clarification-specific (reply history drives the ask→conditional switch); the controls are honest; the Stage A evidence is real (A6: −9.5% vs the population-mean channel, −3.6% vs the best exhibited constant, 46% of the gap recovered).
- **Remaining weaknesses:**
  - The general-reader / η model is not implemented.
  - The conditional execution on tool tasks is unvalidated.
  - The cooperative constraint is not yet met (+3.5%).
  - The ≥10% vs strongest-baseline anchor criterion is not yet shown on any benchmark.
