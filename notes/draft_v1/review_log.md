# Review log (moved out of the draft)

Codex review of draft v1 (2026-12-04): 4/10 (notes/reviews/codex_review_2026-12-04_draft.md).
Applied: sampling-versus-mismatch separation with the sample-size sweep (notes/sweep_results.md, scripts/sweep_sample_size.py); always-stop in Sections 5.1 to 5.3 (OpenDomainQA absolute losses from scripts/abs_loss_odqa.py: n=10 (0.7, 0.2) plug 0.2461, penalty 0.2424, oracle 0.2288, stop 0.2290; n=50 0.2383, 0.2338, 0.2295, 0.2298); 21 and 52 percent; scope of "second dataset"; ratio 2 to 4; auditor framing; deployment advice removed.
Still open: reproducibility appendix (prior, continuation map, estimator, seeds, grids, TV set per intent, splits); family-level intervals for the OpenDomainQA tables (records are their own families there, so record and family intervals coincide, but variation across datasets is not captured); human-check definitions and denominators; read Dong, Rao, Min, Mehri, Tang in context; compact equations and one mechanism figure; Sections 1 to 3 still need a final citation pass.

Codex review of draft v1 after appendix and Section 6 rewrite (2026-12-04): 5/10 (notes/reviews/codex_review_2026-12-04_draft2.md).
Done since the 4/10 review: reproducibility appendix (partial), Section 6 definitions and denominators.
Open, ranked: (1) Section 6.5 says "nothing for the penalty to remove" but 3B has 3 unnecessary asks; rephrase, and drop "the noisier of the two references"; (2) appendix A.5 misstates round 11 equal-harm protocol (it bounds max loss increase on truthful and erasure profiles, not a matched harmful-ask rate), and needs split family counts, grids, repetitions, bootstrap details, template list, NULL versus "unsure" meaning; (3) reconcile 0.0168 vs 0.0173 headroom, 0.0037/0.0045 vs 0.0035/0.0046, 83 vs 86 percent, 0.0038 vs 0.0039, label "484 of 1,000" and per-1,000 rates as normalised; (4) scope "7 to 13 percent" to exact-channel shifts (sweep also shows 64 percent at n=50 with 0.1 overstatement on the other profile), add results inventory; (5) novelty claim, read cited methods, equations, mechanism figure, remove stale notes, "second release of the same benchmark" in Limitations.

Codex review 3 (2026-12-04, after fixes 1 and 2): 5/10 (notes/reviews/codex_review_2026-12-04_draft3.md). Applied after it: 83 to 86 percent, per-1,000 labelling, boundary case 64 percent, run labels in 5.1, recoverability wording in 6.2, Limitations wording, related-work claim softened, compact equation, appendix repetitions. Still open: mechanism figure, prose on what the characterization adds beyond noisy value-of-information selection, read cited methods in full, results inventory, appendix per-experiment subset counts.

## Old next-pass notes
1. Rewrite Section 5.2 once a separate sample-size sweep separates sampling noise from forecast mismatch.
2. Add figures: teaser, gain-versus-harm frontier, flip decomposition, human-check bars.
3. Replace "reliable replies" with the profile names in the abstract if space allows.
4. Check every sentence for length and banned words with the humanizer rules.

