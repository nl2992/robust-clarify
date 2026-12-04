# Paper outline (draft 1, 2026-12-04): when does estimating the user's reply channel make clarification worse?

Status: exploratory decision analysis. Style follows CLAUDE.md (no em-dashes, no banned words, each claim with its number, verbs no stronger than the evidence). Numbers below come from `notes/round*_results.md` and `notes/human_reply_results.md`; nothing here is new.

## Working titles
1. Over-asking from estimated reply channels: a decision analysis of one-question clarification
2. Should the assistant ask? Finite-sample reply forecasts and a constant penalty on ask value
3. When a simple penalty is enough: estimated-channel value of information for clarification

## One-sentence claim
In a one-question ask-or-stop controller with a fixed continuation map, a plug-in value of information built from a few sampled reply forecasts over-asks when real replies are less reliable than the forecast, and a constant penalty on the estimated ask risk removes most of the avoidable loss at small cost on reliable replies; on human replies with a 3B forecaster the frozen penalty changed no decision, although the plug-in still made 3 unnecessary and 3 missed asks against the human-channel oracle.

## Contributions (each bounded)
1. A one-question controlled setting with public/private separation, leakage guard, call ledger and grouped splits (RegretBench ProductRecommendation, 289 usable tasks; OpenDomainQA 3,407 records for transfer).
2. A characterisation of plug-in over-asking: it comes from finite-sample channel estimation in the tested constructions (exact-channel control over-asks 0 of 1,000; estimated channel 516 of 1,000 at n=10), and all observed gains are ask-to-stop flips of marginal asks (round 13).
3. A frozen constant penalty (lambda 0.02) that cuts plug-in loss by 0.0035 to 0.0046 on fresh families at harm of at most 0.0002 on truthful replies (round 12), and comparisons showing no consistent TV-ball advantage at equal harm (round 11).
4. Failure boundaries: confidently wrong forecasts leave 0.04 to 0.16 headroom that no tested correction recovers (round 9); systematic family-level forecast bias of sigma 0.1 or more breaks reliability-conditioned correction (round 6); a label-free proxy for reliability was inert in simulation (round 7).
5. A first human check: two raters on 100 items, kappa 0.67, and an audit of all 22 test items where both raters disagree with the label (22 of 74): in 19 the goal is silent on the asked facet, in 3 the label contradicts the goal (a single auditor); a 3B local forecaster's top reply equals the individual human reply on 0.795 of items (always-option-0 baseline 0.585; 0.855 on the 83 consensus items, which is a different outcome) and the penalty changes no decision on those items.

## Section plan
**1 Introduction (1 page).** Running example: a shopping request, one clarifying question, a user who answers differently than predicted. The problem: value-of-information controllers need P(reply | intent, question), which an LLM can only sample. Gap: prior clarification work evaluates asking policies end to end and rarely isolates the estimation step. Preview of findings and of the null on human replies. Figure 1 (teaser, repo schematic style): problem, plug-in over-asks, penalty flips marginal asks.

**2 Setting and controller (1 page).** States, actions, defer loss 0.25, question cost 0.05; stop risk vs ask risk R(q); fixed shared continuation map; ties go to stop; plug-in, penalty, TV-ball, oracle (diagnostic). What is public and what is evaluator-side; leakage guard.

**3 Data and construction (0.75 page).** RegretBench ProductRecommendation controlled adapter; exclusions (88 records, reasons); family-grouped splits; OpenDomainQA as fresh families (3,407 buildable of 6,286). The ClarifyBench track and why it was not the primary benchmark (flat call list, heuristic first-request cut) goes to the appendix.

**4 Synthetic reply channels (0.5 page).** Truthful, erasure, mixed mistaken (e.g. 0.7 truthful, 0.2 misleading), heterogeneous random; sample sizes n=10 and 50. Stress tests, not models of people.

**5 Results on simulation (2 pages).**
5.1 Plug-in over-asking and oracle headroom (up to 0.020 at n=10).
5.2 Mechanism: ask-to-stop flips, exact-channel control (round 13 table).
5.3 Penalty vs TV at equal harm; sensitivity map (rounds 10, 11).
5.4 Fresh-family replication with an independent channel mechanism (round 12 table).
5.5 Boundaries: confident-wrong forecasts, systematic bias, conditioning (rounds 6, 7, 9). Figure 2: gain vs harm frontier for penalty and TV.

**6 Human check (1 page).** Rating protocol (offline page, two raters, 100 items from 38 tasks (the pack) and 48 tasks in the controller evaluation (the pack's 38 tasks plus the 10 whose items were all in the pack; see human notes)); agreement; label underdetermination audit; forecasters (Qwen2.5-1.5B and 3B, 500 calls each); results: 3B 0.855 vs 0.585, 1.5B 0.70; penalty changes no decision; 1.5B under-asks. Table 3.

**7 Discussion (0.5 page).** Decision principle: a constant penalty helps when estimated ask value is inflated by sampling error and does not help when forecasts are accurate or confidently wrong. Practical reading: check the forecast agrees with a small human sample before adding a correction. Relation to calibration and selective asking.

**8 Limitations (0.5 page, required).** Simulated channels; one adapter plus one transfer set; fixed continuation map; two project-member raters; 48 tasks, no powered human test; three model families not reached (only Qwen2.5 usable); conditioning unvalidated; rounds 1 to 11 reused families, so only round 12 is a fresh check; margins chosen after inspection.

**Appendices.** A: full sensitivity map and frontier (rounds 10, 11); B: power analyses (conditional); C: ClarifyBench audit and definition of I tasks; D: prompts, parser, ledger (1,000 local calls, no API); E: human pack instructions and item filter.

## Figures and tables
- Fig 1 teaser. Fig 2 gain/harm frontier. Fig 3 flip decomposition bars (harmful avoided vs beneficial suppressed). Fig 4 human-check bars (mode vs consensus, baseline).
- Table 1 controllers and parameters. Table 2 round 12 fresh-family results. Table 3 human check. Table 4 failure boundaries.
- All generated from scripts in `paper/figures/` using the shared style; none exist yet.

## Evidence gaps before writing
1. A second and third forecaster family (only Qwen2.5 works locally; Phi-4-mini needs quantisation; others failed parsing or have incomplete downloads). Decide whether to claim "small local models" with one family.
2. A human test where over-asking can occur (weak forecaster, uncertain items), labelled exploratory.
3. More raters or naive users; 74 test items and project-member raters limit the claim.
4. A decision whether to describe the sequential setting (the original multi-question plan) as future work only.
5. Re-run codex review on the outline (current rating 8/10 was on the simulation analysis only).

## Venue fit
Short or findings-style analysis paper (ACL 2027 findings or workshop on interactive and human-centred NLP). The simulation-only version is unlikely to carry a long-paper claim; the human check is what makes it a language paper, and it is small.

## Changes after Codex review of this outline (7/10, ready to draft after a CPU audit)
- Done: audit of all 22 test items; individual-reply comparison (0.795 vs 0.585); unnecessary/missed-ask accounting and always-stop loss (0.2240 vs plug-in 0.2021 for 3B).
- To do in the text: state that the penalty is equivalent to raising the question cost from 0.05 to 0.07 and say what the analysis adds (the estimation-error account and where the shift fails); call exact-channel zero over-asking a consequence of the controller definition; separate sampling noise from forecast mismatch across n; present the human study as a feasibility check and an adapter-validity warning, not practical benefit; keep sequential clarification as future work; fix the stale "no calls" statement in the protocol.
