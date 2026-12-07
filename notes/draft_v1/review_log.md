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


## Codex review 5 (2026-12-05 03:31): 5/10 (notes/reviews/codex_review_2026-12-04_draft5.md)
Status of r4 fixes: 1 partial (omitted 87% exact-channel case), 2 partial (literature claim repaired, significance weak), 3 substantially resolved ("equal harm" overstated), 4 partial (split counts wrong for two-question subset), 5 protocol and decomposition resolved, presentation partial.
Numerical checks that pass: Table 1 recovery (20.0, 18.1, 52.5, 86.5 percent), Table 1b, exact endpoint (-0.0006), +0.0039, 64.05 percent, 21/52 percent, Table 4, Table 5.
Open, ranked:
1. Sweep cell `overstate0.1 exact|p50_30` (plug 0.21970, penalty 0.21881, oracle 0.21868) closes 87.29 percent (absolute gain 0.00089 of headroom 0.00102). Add to Table 2 and drop the "sampling error is correctable, mismatch is not" dichotomy; narrow introduction claim 2.
2. Sharpen the contribution independent of the penalty (exact inputs recovering the oracle is structural; penalty is a higher question cost; always-stop wins at low n). Centre measured failures, absolute losses, boundaries.
3. A.4 split counts: `precheck_round11.py` keeps tasks with at least two questions: development 94 tasks / 93 families, test 82 / 77, pooled 176 / 170. Check other two-question scripts. Section 2 says labels are public and also evaluator-only; state the actual inputs and how the label-dependent continuation map is supplied.
4. Table 4: say "common development harm budgets", report realised development harm per selected setting, conclude "no consistent winner", not equality.
5. Section 6.5: the +0.157 paired difference compares model-consensus (0.855, 83 items) with consensus-reference (0.699, 83 items), not model-reference (0.66, 100 items); say so. 1.5B reference-agreement lower bound is 0.4845 (0.48, not 0.49). Consolidate repeated contribution statements and caveats.

## After Codex review 5 (2026-12-05)
Applied r5 items 1, 3, 4, 5 (commit 95e2f25) and r5 item 2 (contribution): abstract, introduction findings and Discussion now lead with sign and scale (plug-in worse than never asking by 0.0254, 0.0148, 0.0076, 0.0021 at n of 5, 10, 50, 200 on the (0.7, 0.2) profile; reliable replies favour asking at every n; oracle gains only 0.0006 to 0.0008 over never asking), with the penalty and ball as variants. Not yet re-reviewed by Codex.

## Codex review 6 (2026-12-05 16:22): 6/10 (notes/reviews/codex_review_2026-12-05_draft6.md)
Status of r5 fixes: 87 percent case resolved; Table 4 wording resolved; splits and label access substantially resolved (family definition still wrong); contribution partially resolved; Section 6.5 statistic named correctly but the sentence introducing it still claims a different comparison. All principal numerical checks pass.
Open, ranked:
1. Add a compact analytical explanation tying question cost, deferral cost, reply errors and the true ask advantage to the main result, and separate what follows from the loss construction from what the task distribution contributes (the mistaken profile leaves the oracle almost nothing over never asking).
2. Table 3 (frozen) reports correction minus plug-in only; the absolute never-ask comparison comes from the separate two-draw run. Recover plug-in, correction, oracle and never-ask losses from the frozen run if retained, or state that the frozen run confirms correction gains and the absolute baseline relies on a separate descriptive run.
3. Discussion says "worse than never asking below about 200 samples": plug-in is still worse at 200 (+0.0021 [+0.0012, +0.0029]); only the penalty is indistinguishable there. Say "at all tested finite sample sizes through 200". Note priors are redrawn per sample-size cell, so no estimated crossover.
4. Appendix A.3: the family id is built from the first 60 characters of normalised prompt text in the adapter, not a source task id. Replace "ODQA used only for one frozen evaluation" (absolute-loss and flip runs came later).
5. Section 6.5: rewrite the conclusion around the computed statistic (model-consensus vs consensus-reference on 83 items) or add a directly relevant paired comparison; 1.5B consensus upper bound is 0.7949 (0.79, not 0.80). Compress: about 6,000 words; consider moving correction variants (5.6, 5.7 detail) to an appendix.

## Codex review 7 (2026-12-06 00:30): 6/10 (notes/reviews/codex_review_2026-12-06_draft7.md)
Items 3 (sample-size wording) resolved; 4 (family definition) substantially resolved; 5 (human inference) resolved, compression partial; items 1 (analytical explanation) and 2 (frozen run vs never-ask) deliberately still open. Numerical checks pass (71/83 vs 58/83 matches give +0.157).
Found: the Figure 1 image link was dropped from the draft in the abstract/introduction rewrite; restored (figures/fig_mechanism.png).
Open, ranked:
1. Add a compact derivation: true ask advantage A_q = R_stop - R_q; a harmful ask needs A_q < 0 with a positive estimated advantage that is selected; relate the margin distribution to question cost, deferral and reply errors; say what follows from the construction versus the tasks.
2. Section 5.5: state that the frozen run confirms relative correction gains and the absolute never-ask conclusion rests on the separate descriptive run, or recover absolute losses from retained outputs.
3. Shorten: cut Section 5.6 to its conclusion plus an Appendix B pointer; remove repeated boundary and limitation statements across Sections 5 to 8; about 5,485 words.
4. Appendix A.4 ODQA wording chronologically (fresh for the frozen evaluation; later reused by Section 5.1 and 5.4). Describe "source task family" in the main text as a prompt-prefix grouping.
5. Section 5.1: "oracle improves only when replies are mistaken" excepts the understated truthful forecast (oracle advantage 0.0057); restrict to unshifted sampling experiments. Section 4: replies "less reliable than the estimate" does not describe unbiased multinomial estimation; distinguish finite-sample error from overstated reliability throughout.

## Codex review 8 (2026-12-06 17:50): 6/10 (notes/reviews/codex_review_2026-12-06_draft8.md)
Resolved: frozen-run never-ask comparison (item 2), provenance/chronology (item 4). Partial: analytical explanation, compression (about 5,997 words), scoping.
Open, ranked:
1. Section 5.4 "penalty costs at most lambda per helpful ask it removes" is false under estimation error (suppression gives estimated advantage in (0, lambda], true A_q <= lambda - e_q). Remove or restrict to exact scoring.
2. Scope "fixed reliability" statements (abstract, 5.1, 5.5 closing, Discussion opening) to the tested profiles, controller and sample sizes; the contrast is among three tested constructions, not a general rule.
3. Compression: consolidate baseline repetition across abstract, intro, 5.1 to 5.5, Discussion.
4. "A tie" at (0.5, 0.3), n=50 is +0.0000142 for penalty and +0.0000698 for plug-in: say approximately equal at reported precision and name the controller.
5. 5.1 "oracle improves only when replies are mistaken" (erasure advantage 0.0002); 5.6/B.1 "ball gains about 0.002 more" fails at (0.5, 0.3) n=50.

## Typeset check (2026-12-06, long paper target)
`notes/draft_v1/build/md2tex.py` converts the draft to ACL review-style LaTeX (no pandoc). Body through Related work ends about two-thirds down page 8; references follow. Tables are auto-shrunk and wide tables span both columns, so this is an estimate with under one page of slack. If a hand-typeset version overflows, move Table 4 (human decomposition) and Table 2 detail to an appendix.

## Codex review 9 (2026-12-06 evening): 6/10 (notes/reviews/codex_review_2026-12-06_draft9.md)
Resolved: false penalty bound, scoping (substantially), compression, overbroad summaries. Partial: "tie" wording (Discussion should name the penalty).
Open, ranked:
1. Contribution thin for a long paper: sign depends on selected channels and continuation map (0.8, 0); a sensitivity analysis (continuation map, question cost) or a controlled explanation of which channel features set the sign would help.
2. Section 5.4: "sign follows from the construction" overstated; the 0.034/0.032 per-harmful-ask ratios are rough (numerator includes missed asks); -0.026 to -0.154 are cell averages.
3. "zero" for random-profile penalty gain at n=50 (really +0.000004, interval spans zero); Appendix B.2 "no controller gains" on (0.5, 0.3) n=50 (0.0000556); Discussion should name the penalty.
4. Section 4 says n is 10 or 50 (sweep also uses 5, 200, exact); state the two-question restriction in the main setup.
5. Intro point 4: cite Sections 5.2 and 5.5 for the 18 to 86 percent range.

## Sensitivity analysis (2026-12-07, Codex r9 item 1)
Ran scripts/sensitivity_mu_cost.py (264 cells, 370 s, reproduces Table 1b at the paper setting). Findings: continuation reliability 0.6 to 1.0 with no misleading replies changes nothing; the sign on (0.7, 0.2) flips with cost 0.02 (n of 50), a matched map or deferral 0.40; (0.5, 0.3) flips only with a matched map at cost 0.02; the random profile reverses at cost 0.10 or deferral 0.15 at n of 10. Added Section 5.7, Appendix C, abstract/intro/Discussion/Limitations scoping. Typeset check: body ends on page 8, references begin page 9.

## Codex review 10 (2026-12-07): 6/10 (notes/reviews/codex_review_2026-12-07_draft10.md)
Items 2 to 5 resolved; item 1 partially resolved (sensitivity grid verified: 42 estimates and 84 endpoints match the JSON). Open, ranked:
1. Contribution depth: add a compact predictive explanation using the true-advantage distribution, or an experiment with a feasible continuation built from an estimated channel (one of the two, not both).
2. Section 5.7 "sign marks where oracle headroom is small" is imprecise: report loss pieces instead (plug-in minus oracle 0.01579 vs oracle gain over stop 0.00056 at the paper map; 0.00475 vs 0.01107 at the matched map, (0.7, 0.2), n of 10).
3. Narrow "what matters is whether the map knows how replies mislead" to "a continuation matched to the full reply channel changes the sign".
4. Discussion "cannot create value the reply channel does not hold": add "under the specified continuation and losses". Limitations "one design choice at a time": the grid crosses map and cost.

### r10 fixes (2026-12-07)
Items 2 to 4 applied in Section 5.7, Discussion and Limitations: loss decomposition replaces "headroom" wording, matched-map claim narrowed, "under the specified continuation and losses" added, Limitations now says the grid crosses map and cost. No numbers changed. Item 1 (contribution depth) open.

### r10 item 1: true-advantage account (2026-12-07)
Added scripts/true_advantage.py (same draws and seeds as Table C1; reproduces oracle gains 0.00056 and 0.01107 and oracle ask rates 0.024 and 0.476), Table C2 in Appendix C, a compact account in Section 5.7 (A positive in 0.024 of draws at the paper map vs 0.476 matched; error SD 0.087 vs 0.044; harmful asks 0.483 vs 0.239). Compressed 5.7 and the Discussion to keep the body on page 8 (typeset check: references start page 9). Not yet re-reviewed by Codex.

### Codex review 11 (2026-12-07): 6/10
r10 items 2 to 4 resolved; item 1 improved (Codex verified Table C1: 42 estimates, 84 endpoints; Table C2: 48 statistics). Open: (1) "predicts over-asking" overstated, say "helps explain the observed cases"; contribution significance remains the acceptance concern. (2) Table C2 caption conflates best-question A and selected-question A; define A_* = max A_q and A_qhat, and show undefined conditional mean as a dash. (3) Abstract still says "a continuation map that knows how replies mislead"; use "matched to the full true reply channel". (4) Add the exact identity plug-in minus stop = -P(ask) E[A_qhat | ask] (paper map 0.015228, matched -0.006311). Review file: notes/reviews/codex_review_2026-12-07_draft11.md.

### r11 fixes (2026-12-07)
Items 1 to 4 applied: abstract wording matched to "matched to the full true reply channel"; "predicts" replaced by "help explain the cases we ran" with an explicit untested-predictor note; exact identity plug-in minus stop = -P(ask) E[A_qhat | ask] added to 5.7 (+0.0152 paper, -0.0063 matched); Table C2 now separates A* from the asked question's A, with a dash for the undefined mean. Trimmed the Discussion's repeat of Section 5.6 and two 5.7 sentences to keep references on page 9. No numbers changed.

### Codex review 12 (2026-12-07): 6/10
All four r11 items resolved; Codex verified 47 Table C2 entries, 42 Table C1 estimates and 84 endpoints against the JSON, and the identity to 1e-12. No overclaims found in abstract, intro, Discussion, Limitations. Open: (1) contribution depth remains borderline (accounting plus measured scale and sign on one benchmark with synthetic channels); (2) Table C2 caption denominators, fixed in the same commit. Review file: notes/reviews/codex_review_2026-12-07_draft12.md.
