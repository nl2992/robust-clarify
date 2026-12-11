# hkustdial framing pass (tech-paper-template + idea-evaluator)

Written 2026-11-28 before round 0, so the ARIS refinement starts from a checked logic chain. Inputs: `PLAN.md`, `notes/novelty.md`, `notes/literature.md`, `notes/env_audit.md`, `src/rclarify/`, `experiments/figures/fig1_overasking.csv`.

## 1. tech-paper-template

**Paper type:** Technique paper (a new decision rule for an existing problem: when an LLM should ask). It is not a New-Problem paper. The problem (imperfect users break clarification policies) is already shown by RegretBench, ClarifyMT-Bench and Ask2Decide, so claiming the problem as the contribution would fail F1.

| slot | content |
|---|---|
| Background | LLM agents decide between answering, asking, a conditional answer, and abstaining. VoI/EVPI policies (Dong et al. ACL 2026; SAGE-Agent) choose the question with the highest expected decision gain. |
| Limitation 1 | They score a question with the agent's *own* reply model K̂, which assumes a cooperative, truthful user. Ask2Decide finds that people withhold the correcting fact in 43% of replies vs 7% for simulators. |
| Limitation 2 | Our sandbox shows the cost: nominal VoI keeps asking (3 questions) and pays **+22% decision cost at ρ=0.2** and **+31% at μ=0.1** over the oracle that knows the true channel (15.75 vs 12.86 and 13.73 vs 10.48). |
| Limitation 3 | The obvious fix, worst-case (max–min) robustness over a channel set, **collapses to never-ask** (cost 12.86 = never-ask on every grid point), while the oracle that knows K reaches 10.5–11.1 when μ ≤ 0.2. Robustness as usually done throws away all the value of asking. |
| Key idea | Treat the user's reliability as a *latent variable that the dialogue itself reveals* (non-answers are observed; contradictions are partly observed). Plan over the joint belief on (intent, reliability), and hedge only the part that cannot be learned. |
| Challenge 1 | Reliability is per-user and must be inferred from 1–3 replies: there is no data within one dialogue. |
| Challenge 2 | Misleading replies are not self-identifying: a wrong "yes" looks like a right "yes". |
| Challenge 3 | Real replies are free text, not labels. The channel must be read out of language. |
| Module 1 (→C1) | Population prior over reliability from logged/simulated dialogues (empirical Bayes), updated per user within the dialogue. |
| Module 2 (→C2) | Regret-based hedging (minimax regret over the unidentifiable μ) instead of max–min cost, so the policy does not collapse to never-ask. |
| Module 3 (→C3) | An LLM reply reader that maps a reply to (answer label, NULL/hedge, confidence), calibrated on held-out dialogues. |
| Contributions | (1) Formalisation + the collapse result (max–min → never-ask; nominal over-asking bound). (2) Reliability-adaptive VoI (the method). (3) Structural result: with truthful/NULL replies the joint posterior factorises, so the Bayes-adaptive DP is exact on state (b, #NULL, #answered). (4) Evaluation on ClarifyBench + AskBench/OR-Clarify with independent persona simulators. |

**Self-consistency checks**
1. Limitations → key idea: pass. L1 and L2 are fixed by learning K; L3 is fixed by hedging with regret rather than cost.
2. Key idea → challenges: pass. All three come from "infer reliability from the dialogue".
3. Challenges → modules: pass, one to one.
4. Modules → contributions: **weak spot.** Contribution 3 (the factorisation) only holds when μ = 0. It must be stated as the special case that makes the method exact, with Module 2 covering μ > 0. Do not oversell it as a general theorem.

**Severity:** MAJOR. There are four contributions with three modules, so merge contributions 1 and 3 into one "analysis" contribution.

## 2. idea-evaluator

- **First impression:** a Technique paper with a clear mechanism story, provided the method beats both nominal VoI and plain robustness. As it stands, PLAN.md's RC-2..RC-5 ladder is four methods, which is contribution sprawl.
- **Fatal-flaws audit**
  - F1 novelty: robust POMDPs and Bayes-adaptive POMDPs are textbook. *Not fatal* if the contribution is the clarification-specific structure (observable NULLs make reliability learnable; the factorisation) and the empirical result, and not "we apply robust POMDP". MAJOR.
  - F2 data-refuted mechanism: the sandbox already refutes plain max–min robustness (it collapses to never-ask). **This is a CRITICAL flaw for RC-3/RC-4 as written in PLAN.md**, so they cannot be the headline. Reliability adaptation (RC-2) is not refuted: the oracle gap (≈1.7 cost units at μ=0.2) is the headroom it must capture.
  - F3 evaluation validity: synthetic channels on LLM simulators are stress tests, and a reviewer will ask whether real users look like this. Mitigate with independent persona simulators (RegretBench, ClarifyMT) and Ask2Decide-style statistics. MAJOR.
  - F4 baseline strength: ClarifyAgent's persona Forecaster is a prompted version of the same idea. It must be beaten. MAJOR.
- **Five dimensions:** Higher 6 (decision cost −10% is the target, not yet shown); Faster 5; **Stronger 8** (robustness to user behaviour is the core); Cheaper 6 (no post-training); Broader 6 (any VoI/EVPI agent can use it).
- **Paradigm-shift probe:** it challenges a hidden assumption: that the agent's reply model is the user. That is moderate, not a paradigm shift.
- **Feasibility:** CPU sandbox plus API-model benchmarks. Hugging Face data must be fetched locally (env_audit blocker).
- **Verdict: Accept with Revisions.**
  1. Collapse RC-2..RC-5 to one method (reliability-adaptive VoI) plus one supporting piece.
  2. Make the collapse of max–min robustness a *finding*, not a method.
  3. Make RC-5 (calibrated severe-error control) optional or appendix.
