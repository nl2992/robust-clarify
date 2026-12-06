# Pipeline Summary

**Problem:** LLM clarification (answer / ask / conditional / abstain) when the user-reply model is unreliable
**Final Method Thesis:** Treat each reply, including a non-answer, as evidence about the value of further interaction. Choose among asking, answering, conditional answering and abstaining by Bayesian lookahead over (intent, answer propensity, conditional error).
**Final Verdict:** REVISE, 7.75/10 after 3 rounds (5.5 → 6.95 → 7.75). READY requires implementation plus results.
**Date:** 2026-11-28

## Final Deliverables
- Proposal: `refine-logs/FINAL_PROPOSAL.md`
- Review summary: `refine-logs/REVIEW_SUMMARY.md`
- Refinement report (every negative → resolution): `refine-logs/REFINEMENT_REPORT.md`
- Experiment plan: `refine-logs/EXPERIMENT_PLAN.md`
- Experiment tracker: `refine-logs/EXPERIMENT_TRACKER.md`

## Contribution Snapshot
- **Dominant contribution:** reply-history-aware communication decisions (RA-VoI). Updating the user's answer propensity causes useful action changes (ask → conditional / answer) beyond a tuned fixed noisy channel and an update-off control.
- **Optional supporting contribution:** Lemma A (ideal-gate one-step VoI = E[s]·G_q) and Corollary 1 (controlled ask→conditional switch), as explanatory structure.
- **Explicitly rejected complexity:** DRO/KL balls; robust DP as the headline; RC-5; RL; decay; a regret hedge in the main method; Pareto-dominance claims.

## Must-Prove Claims
- **C1:** lower decision cost under persistent unreliable users; 2% cooperative constraint; not achieved by asking or abstaining more.
- **C2:** the gain comes from history-dependent communication decisions (update-off, dev-selected fixed, the 2×2 with the conditional menu, the switch diagnostic).

## First Runs to Launch
1. R013 + R015: joint η and the general-reader mixture with an enumeration test.
2. R016 + R019: rerun A5 under the uniform burden; the 2×2 adaptation × conditional study.
3. R018 + R021: the mechanism gate with update-off and dev-selected fixed under the 2% constraint.

## Main Risks
- **Conditional answers absorb the adaptive gain.** Mitigation: report the interaction region; C2 becomes the interaction effect.
- **Cooperative constraint.** Mitigation: constrained dev selection; report the attainable margin if unmet.
- **Conditional execution on tool tasks.** Mitigation: run the conditional pilot in a text-answer environment.

## Next Action
- Proceed to `/run-experiment` on M0–M1 (CPU sandbox).
