# Research plan: goals, success criteria, experiments, SOTAs

*The Risk of Asking: Robust Value of Information for LLM Clarification under Imperfect User Feedback.* ACL 2027 main, Dialogue & Interactive Systems.
Written 2026-11-28 from: the research brief (§§11–17), `notes/novelty.md`, the Phase-1 sandbox (`experiments/figures/fig1_overasking.*`), and the competitor papers in `papers/pdf/`. Numbers below are as reported by each paper and have not been reproduced yet.

---

## 1. Goal

Show that clarification policies which assume a cooperative user make **systematically worse decisions when real users reply vaguely, wrongly or not at all**. Then give a policy that **keeps the benefit of asking under ideal users while avoiding the losses under imperfect ones**, with a statement of when and why it works.

## 2. Objectives

| # | objective | deliverable |
|---|---|---|
| O1 | **Diagnose.** Measure how much nominal VoI / EVPI policies degrade when the response channel is misspecified (null, misleading and decaying replies), on real benchmarks rather than only in the sandbox | E3, E5 tables; Figure 1 (sandbox) + Figure 2 (benchmarks) |
| O2 | **Method.** Develop a policy that is robust to the response channel *without* collapsing to "never ask". The sandbox shows plain max-min does collapse, so the candidates are RC-2 (online reliability estimation), minimax-regret DP, and data-driven ambiguity sets | `policies/rc2.py`, `dp.py` regret mode, E5 |
| O3 | **Theory.** Prove at least one non-generic result: (a) an H-step over-asking bound for nominal VoI in terms of ρ_assumed − ρ_true, (b) the robust ask threshold and its monotone structure, or (c) a finite-sample guarantee under bounded channel shift | appendix proofs + a sandbox check of each |
| O4 | **Risk control.** Calibrate a severe-failure constraint P(H_π) ≤ ε on held-out dialogues, using the policy's monotone structure to beat generic LTT | E9 |
| O5 | **Generalise.** Show the gains hold on held-out domains and **independently built** simulators (RegretBench and ClarifyMT personas, Ask2Decide CalOp if released), not only on our own channels | E10 |

## 3. Success criteria

### 3a. Go/no-go gate (end of Stage B2, about 3 weeks)
Continue with a long paper only if **all** of these hold:
1. **Degradation is real.** Nominal VoI/SAGE decision cost rises ≥ 10% when ρ_true is 0.2–0.3 below ρ_assumed, on ≥ 2 benchmarks. *(Sandbox: +25% at ρ = 0.2, +15% at μ = 0.1, so this is met synthetically; see `notes/stage_a_results.md`.)*
2. **The robust policy recovers ≥ 50% of that gap** without trivialising. Its question rate must stay ≥ 50% of nominal's under oracle users, and its abstain/never-ask rate must not exceed the oracle-ρ policy's by more than 10 points. *(Sandbox: max-min **fails** this, while the narrow band [0.5, 0.9] passes at low ρ. This is the open item.)*
3. **Non-inferior under ideal users.** At most +2% decision cost vs nominal when the user is oracle/helpful.

If 1 holds but 2 doesn't, fall back to a **short paper**: the diagnosis (O1) plus conditional answering (E8). If 1 fails on real benchmarks, stop and re-scope.

### 3b. Paper-level targets (internal, from brief §17, updated)
| metric | target |
|---|---|
| total decision cost under channel misspecification | **−10%** relative vs the strongest baseline |
| severe failures (loss ≥ severe threshold) | **−20%** relative |
| questions per task | fewer at matched task success |
| task success under oracle users | non-inferior (≤ 1 pt drop) |
| normalised regret (RegretBench definition) | lower than the strongest baseline on ≥ 2 of 3 personas |
| coverage | ≥ 3 datasets (≥ 1 with executable outcomes), ≥ 4 backbones (≥ 2 open-weight), ≥ 1 independently built simulator |
| statistics | ≥ 3 seeds; paired bootstrap 95% CIs; report every cell, not only wins |
| theory | ≥ 1 theorem from O3 with proof, matched by a sandbox check |

### 3c. What would *not* count
- Fewer questions on its own: the headline is end-to-end decision cost.
- Wins only under our synthetic channels. They are stress tests, not models of people.
- Wins that come from abstaining more. Abstention rate is reported next to every cost number.

---

## 4. What to borrow from each paper

| paper | borrow | do not copy |
|---|---|---|
| **Dong et al. VoI** (ACL 2026) | The **RC-1 baseline** itself: LLM-elicited b(θ) as strict JSON, K(y given q, θ) predicted by the LLM, NetVoI = VoI − c, greedy stop rule. Also its tasks: mixed-stakes 20Q (U = 1 animals vs U = 10 medical) and the cost sweep. | its implicit assumption that K is correct; we perturb exactly that term |
| **SAGE-Agent** (ACL F 2026) | **ClarifyBench** (A/E/I splits, programmatic tool-call scoring), aspect-structured EVPI, its λ-penalised score and stopping rule (max Score < α · max π). It is the main reproduction target. | "simulating perfect resolution" inside EVPI; that is the K = oracle assumption |
| **Ask2Decide** (arXiv 2611.13015) | The **motivating statistic** (43% vs 7% of replies withhold the correcting fact), the **∆ = 0 twin-fact control** design for E6, exact regret labels from a solver, and CalOp for E10 if released | — (no policy to compete with) |
| **RegretBench** (2607.21143; code public, CC-BY-4.0 data) | The **regret metric**: R = U − λ·assistant tokens − penalties, normalised against the best answer-now baseline. Its **cooperative / vague / contradictory personas** (GPT-5 Nano replier) serve as an independent simulator family for E10, plus its AmbigDocs / CondAmbigQA / PSCon tasks | its reference planner is semantic, not an oracle; state this when quoting regret |
| **ClarifyMT-Bench / ClarifyAgent** (2512.21120) | **Six personas**: precise, partial/vague, off-focus, contradictory, factually-wrong and refusal, which map almost one-to-one onto our channels (helpful, low-ρ, null, μ > 0, μ ≫ 0, impatient). Its **persona-inference Forecaster** is the prompted analogue of RC-2, so it is a must-beat baseline | its 8B-model results (88.4 second-turn) use its own metric; reproduce rather than quote |
| **CIGAsk** (EMNLP F 2026) | **Counterfactual information gain** IG = log P(y* given h) − log P(y* given h without u_t) as an *entropy-free* measure of a reply's realised value. It fits E6 and could estimate ρ from data. It also has the PACIFIC / AbgCoQA / AmbigNQ setups | single-seed results; its simulator is cooperative (it notes that a weak simulator was intent-inconsistent in 7 of 8 audited cases, which is useful motivation) |
| **Deng et al.** (ICML 2026; code: Demi-deng2/IG-clarifier) | The **τ-bench** retail/airline setup with executable outcomes, the "no need to ask" action, and the **strict simulator** insight that a loose user lets a clarifier hack the reward | the reported gain is small (17.8 vs 15.4 avg success) and the abstract and table numbers differ; don't over-rely on it |
| **AskBench** (ACL F 2026) | AskMind / AskOverconfidence (400 + 400), the checklist (`required_points`) protocol, and the rubric reward as a training-free scoring aid | judge-scored outcomes, so use only as a secondary dataset |
| **CAP** (ACML 2025) + **LTT / CRC** | The conformal-threshold framing for an **abstain gate** (RC-5). Note that CAP gives only marginal split-conformal coverage and the two-threshold case is informal, which is room for our O4 | its MCQA setting; it never chooses to ask |
| **Robust MDP/POMDP** (Nilim & El Ghaoui 2005; Osogami 2015) | (s,a)-rectangularity, which our (θ,q)-rectangular set and the extreme-point argument already instantiate | presenting a generic robust POMDP as the contribution |
| **Rao & Daumé 2018; Kobalczyk et al. 2025; Rainforth et al. 2023** | VoI/EVPI and BED background for the related-work framing | — |

---

## 5. SOTAs and baselines to beat

| baseline | where | number to beat (as reported) | what we must show | priority |
|---|---|---|---|---|
| **Dong et al. VoI** (RC-1) | 20Q mixed-stakes, Ambiguous WebShop, our channels | no fixed number; we reimplement it | lower decision cost when K is misspecified, equal under oracle | essential |
| **SAGE-Agent EVPI** | ClarifyBench | +7–39% coverage with 1.5–2.7× fewer questions vs its baselines | lower cost at matched coverage under imperfect replies | essential |
| **ClarifyAgent** (persona inference) | ClarifyMT-Bench, our channels | 88.4 / 88.0 second-turn (Llama-3.1-8B / Qwen-2.5-7B) | decision-theoretic reliability handling beats prompted persona inference | essential (new) |
| **CIGAsk** (RL + CIG) | PACIFIC, AbgCoQA, AmbigNQ | F1 0.795 on PACIFIC (Qwen2.5-7B); clear-query ask rate 0.26 | better consequence-sensitive decisions, no RL training | high |
| **Deng et al. IG clarifier** | τ-bench retail/airline | 17.8 avg success, 1.3 clarifier calls | more robust to imperfect replies at similar call count | high |
| **AskBench RLVR** | AskMind / AskOverconfidence | AskMind acc 0.615, coverage 0.679 | competitive without training | medium |
| **DialogGRPO** | VagueBench | to extract | competitive multi-turn efficiency without post-training | medium |
| **CLAM** | AmbigQA-style | — | better risk–coverage curve | medium |
| **CAP / LTT** | abstention gate | marginal 1−α coverage | tighter or structured risk control (O4) | medium |
| **Strong prompting baseline** | all | — | gain beyond "consider the costs" prompting | essential |
| **Nominal POMDP / max-min robust POMDP** | sandbox + all | sandbox: max-min = never-ask (12.86) | gain attributable to *our* uncertainty construction | essential |
| **Frontier models, answer-now / ask-once** | RegretBench | Gemini 3.1 Pro N.Regret 0.5625; GPT-4.1 0.5823 | lower normalised regret, especially under vague / contradictory personas | high |

---

## 6. Experiment plan

### Stage A: synthetic sandbox (CPU, week 1). `src/rclarify/`, `scripts/`
| id | experiment | output | status |
|---|---|---|---|
| A1 | over-asking map: nominal vs max-min vs oracle over ρ and μ | Fig. 1 | **done** |
| A2 | **RC-2:** Beta posterior on ρ (NULL replies are observable) and a contradiction-based μ estimate, updated across turns and users; re-plan with the plug-in or posterior-predictive channel | Fig. 1 + RC-2 curve | next |
| A3 | **minimax-regret DP:** min over π of max over K of [J_π(K) − J*_K], vs max-min | Fig. 1 + regret curve | next |
| A4 | theory checks: closed-form threshold ρ* vs DP switch point; H-step over-asking bound vs observed gap | table | next |
| A5 | E8 (synthetic): conditional answer vs ask as k, cond_cost and μ vary | heatmap | next |
| A6 | heterogeneity: mixture users; what's lost by a population-level ρ vs a per-user ρ | table | later |

### Stage B: benchmarks (API + open models, weeks 2–5)
Environments: **ClarifyBench** (primary), **OR-Clarify** (executable), **AskBench** (secondary, judge), **τ-bench** (executable tool use), **RegretBench + ClarifyMT personas** (independent simulators).
Backbones (≥ 4): Qwen-2.5-7B, Llama-3.1-8B (match ClarifyAgent and CIGAsk), plus two frontier API models.

| id | brief E | experiment | grid | primary metric |
|---|---|---|---|---|
| B1 | E1 | reproduce RC-1 (Dong) and SAGE on ClarifyBench_A; one SAGE number within ± 3 pts | 1 backbone first | coverage, #Q |
| B2 | E3, E5 | **channel wrapper** around the LLM user simulator (P4.3b); sweep reliability and misspecification | ρ ∈ {1, .8, .6, .4, .2}, μ ∈ {0, .1, .2}, decay ∈ {1, .5} | decision cost, severe rate |
| — | — | **go/no-go gate (§3a)** | | |
| B3 | E2 | cost–accuracy frontier: vary ask cost c | c ∈ {0.5, 1, 2, 4} × L | Pareto front |
| B4 | E4 | intent-prior misspecification: temperature or ensemble perturbation of b | T ∈ {0.5, 1, 2} | cost |
| B5 | E6 | entropy reduction vs realised value: CIG and ∆ = 0 twin facts (Ask2Decide design) | — | correlation, wasted questions |
| B6 | E7 | one-step vs H ≤ 3 lookahead | H ∈ {1, 2, 3} | cost, latency |
| B7 | E8 | conditional answer vs clarify on real tasks | k ∈ {2, 3} | cost, user-effort proxy |
| B8 | E9 | RC-5 risk-constrained calibration on held-out dialogues; LTT vs structured calibration | ε ∈ {.02, .05, .1} | realised P(H), cost |
| B9 | E10 | held-out domains + **independent simulators**: RegretBench personas, ClarifyMT's six personas, CalOp if released | train on our channels, test on theirs | normalised regret, cost |

### Stage C: writing and stress tests (weeks 6–8)
Ablations: band width, RC-2 prior strength, horizon, backbone size. Seeds ≥ 3. Paired bootstrap CIs. Failure-case analysis, especially where the robust policy loses under oracle users.

### Compute and cost guardrails
Stage A is CPU only. In Stage B, run each grid cell on a 100-task subsample first and expand only the cells that pass the gate. Log every API call's tokens to `experiments/results/` (gitignored).

---

## 7. Risks and mitigations
| risk | mitigation |
|---|---|
| plain robustness is too conservative (already observed) | RC-2 and minimax regret are the core method, not an afterthought |
| reviewers see this as "robust POMDP applied to NLP" | lead with the NLP-specific channel construction (reply types observable from text), the ρ-free-posterior structure, and the independent-simulator results |
| synthetic channels aren't credible | E10 on simulators built by others; cite Ask2Decide's 43% vs 7%; consider a small human study if time allows |
| competitor code is missing (Dong, ClarifyAgent, CIGAsk) | reimplement from the papers; report reimplementation gaps |
| HF data access blocked in the cloud | fetch locally (`scripts/fetch_data.py`) |
