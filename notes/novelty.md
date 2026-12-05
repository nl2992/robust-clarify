# Novelty check: Paper 4 (robust VoI under imperfect user feedback)

Checked 2026-11-28 against the local PDFs (`papers/pdf/`) plus a web sweep. Line references are to `pdftotext -layout` output and are only approximate.

## Verdict

**The angle is still open, but the gap is narrower than "nobody models noisy users".** No paper we found gives a *decision policy that is robust to a misspecified response channel K*. Several papers **evaluate** clarification under vague or contradictory users, though, and one adds **prompt-level persona inference**. The paper therefore has to win on (a) a principled robust policy with a statement about when it helps, and (b) end-to-end decision cost under channel shift. Showing that noisy users hurt is not enough on its own, because RegretBench and ClarifyMT-Bench already show it.

## Checklist from `literature.md`

| question | answer | evidence |
|---|---|---|
| Does Dong et al. (VoI, ACL 2026) model noisy or partial replies? | **No.** K(y given q, θ) is the LLM's own prediction of the reply "assuming θ is the ground truth", marginalised over b. Questions are closed-ended (yes/no or MC), the policy is a greedy one-step NetVoI = VoI − c, and there is no reply-noise term or robustness. Calibration is only checked for b (argmax accuracy), never for K. | §4.1–4.2 (Eq. 3–5); calibration paragraph; Limitations covers question generation, not user reliability |
| Does SAGE-Agent model noisy replies? | **No.** EVPI is computed by "simulating perfect resolution" of the targeted aspects. Its simulator holds the true intent and answers whenever the answer is in K and I. The Limitations section concedes that ClarifyBench "may not fully reflect" real user behaviour. | §5 Step 3; App. C.1.2 Eq. 16; §10 |
| Does Ask2Decide v2 propose a policy? | **No.** It is a benchmark (43 OR planning tasks with exact regret labels and ∆=0 "twin" controls) plus CalOp, a human-calibrated simulated operator built from 79 sessions with 19 people. Its key fact is that after a wrong plan, people withhold the correcting fact in 43% of replies vs 7% for DefaultOp. No code or trace URL appears in v2. | contributions list; §4; Related Work (cites Zhou et al. 2026, Seshadri et al. 2026 and others on over-cooperative simulators) |

## Closest threats (new and important)

| paper | what it already does | how we differ |
|---|---|---|
| **RegretBench** (arXiv 2607.21143, code: github.com/ngocminhta/RegretBench) | §5.4 "Persona Robustness": cooperative, vague and contradictory personas, reporting regret, success and turns per persona. Rewards drop sharply under harder personas. | Evaluation only, with no policy that adapts to persona reliability. **We can reuse its personas as an independent simulator family for E10**, and its regret definition for `metrics.py`. |
| **ClarifyMT-Bench / ClarifyAgent** (arXiv 2512.21120) | Six behaviourally diverse personas (vague, contradictory, off-focus). ClarifyAgent's "Forecaster" *infers the user persona to anticipate behaviour* before the Planner decides ask vs answer. | Prompted, modular agent with no explicit decision-theoretic value and no uncertainty set or guarantee. It is the closest *method* competitor to RC-2, so **it must be a baseline**. |
| Deng et al. (ICML 2026), CIGAsk, DialogGRPO, AskBench | info-gain, counterfactual IG and RL elicitation | None of these models reply unreliability (grep found no noisy, imperfect, misspecified or uncooperative-user modelling) |

## New items from the web sweep, still to read

- *Is That Clear? The Impacts of Clarifying Questions on Human-LLM Interaction*: arXiv 2611.01087 (human study, possibly a source of real reply statistics)
- *CLAIM: Open-domain Active Clarification with Uncertainty Measurement*: arXiv 2608.11631
- *Asking Clarifying Questions for Preference Elicitation with LLMs*: arXiv 2510.12015
- *Drift-Bench* (cooperative breakdowns under input faults): arXiv 2602.02455
- *AppWorld-UL* (diverse agent–user interactions for tool use): arXiv 2607.20536
- SAFER (risk-constrained sample-then-filter, 2510.10193), and randomized/bootstrapped CRC for LLMs (2509.23007): RC-5 calibration neighbours
- Over-cooperative simulator papers cited by Ask2Decide: Zhou et al. 2026; Seshadri et al. 2026; Dou et al. 2025; Wang et al. 2025

## What this means for the plan

1. **Positioning sentence:** "VoI and EVPI clarification policies (Dong et al.; SAGE) assume the user's reply follows the agent's own response model. Benchmarks (RegretBench, ClarifyMT, Ask2Decide) show that real or persona-varied users break this. We give the first clarification policy with guarantees under a misspecified response channel."
2. **Must-have baselines added:** ClarifyAgent (persona-inference prompting) and RegretBench's persona setup. Both are now in `PLAN.md`.
3. **The theory has to carry weight.** A plain robust POMDP is not novel. Candidate contributions that survive this check: (i) a closed-form robust ask threshold and the "posterior is ρ-free when replies are either truthful or null" structure, which makes robust DP exact and cheap (see `src/rclarify/dp.py`); (ii) the worst case sits at the extreme points of a (θ,q)-rectangular channel set, so a band only needs its endpoints; (iii) an over-asking bound for nominal VoI as a function of ρ_assumed − ρ_true.
4. **Human-grounded K:** if Ask2Decide never releases CalOp or its traces, 2611.01087 or a small study are the routes to a non-synthetic channel for E10.

Sources: [Dong et al.](https://arxiv.org/pdf/2601.06407), [SAGE-Agent](https://aclanthology.org/2026.findings-acl.2028.pdf), [Ask2Decide](https://arxiv.org/pdf/2611.13015), [RegretBench](https://arxiv.org/html/2607.21143v2), [ClarifyMT-Bench](https://arxiv.org/html/2512.21120), [Is That Clear?](https://arxiv.org/html/2611.01087), [CLAIM](https://arxiv.org/html/2608.11631v1), [Preference elicitation CQs](https://arxiv.org/html/2510.12015), [Drift-Bench](https://arxiv.org/html/2602.02455v1), [AppWorld-UL](https://arxiv.org/pdf/2607.20536), [SAFER](https://arxiv.org/html/2510.10193v3), [Bootstrapped CRC](https://arxiv.org/html/2509.23007v1)
