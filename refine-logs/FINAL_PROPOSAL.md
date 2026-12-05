# Research Proposal: When to Stop Asking: Reply-History-Aware Communication Decisions for LLM Clarification

> **Status:** after 3 review rounds with gpt-6.1-sol (5.5 → 6.95 → 7.75, REVISE). This version also applies the round-3 fixes, which have not been re-reviewed. The reviewer states that READY needs results, not further specification: see "Path to READY" at the end.

## Problem Anchor
- **Bottom-line problem:** An LLM agent must choose among answering, asking a clarifying question, giving a conditional answer, or abstaining. It has to do this when its belief about the user's intent *and* its model of how the user will reply (the response channel K) are both unreliable.
- **Must-solve bottleneck:** VoI/EVPI clarification policies (Dong et al. ACL 2026; SAGE-Agent ACL Findings 2026) score questions with the agent's own cooperative reply model. When real users give non-answers or wrong answers, these policies over-ask and pay more total decision cost. The standard robust fix (max–min over a channel set) removes asking entirely.
- **Non-goals:** a new benchmark; post-training or RL of the LLM; modelling *why* users are unreliable (psychology); open-ended question generation (we reuse the question generator of the base agent); heavy POMDP theory for its own sake.
- **Constraints:** ACL 2027 (Dialogue & Interactive Systems). API LLMs only, with no GPU training. CPU sandbox. About 40% of one researcher's effort. Data: ClarifyBench (local), AskBench/OR-Clarify (HF, fetched locally), RegretBench personas (GitHub). There is no human study unless it is cheap.
- **Success condition:** On at least 3 environments, under reply channels the policy was not tuned on (independent persona simulators), the method shows (a) ≥10% lower end-to-end decision cost than the strongest of nominal VoI / SAGE / ClarifyAgent, (b) no loss (non-inferiority) when users are cooperative, and (c) the gain does not come from simply asking more or abstaining more.

## Technical Gap
VoI/EVPI clarifiers value a question by the decision gain from a cooperative answer. In the Stage A sandbox (8 intents, 3 yes/no questions, horizon 3), nominal VoI over-asks: **+25%** decision cost at ρ=0.2, **+15%** at (ρ=0.7, μ=0.1) and **+39%** at μ=0.2. Max–min robustness and minimax regret over plug-in planners both sit near never-ask; minimax regret is only 9% better than never-ask in worst-case regret.

Reply history is evidence about how much *further* interaction is worth, and the right response to that evidence is often a **conditional answer**. Under the previous conditional-cost model, conditional answers cut oracle cost by 28–63% (A5); this is being rerun under the uniform burden.

Neither of the closest approaches makes this choice:
- Abstention-aware Bayesian active learning (BALAF) learns response propensity for labelling. It does not make consequence-sensitive choices among ask / answer / conditional answer / abstain.
- ClarifyAgent's prompted persona forecaster re-estimates cooperativeness but has no value calculation.

## Method Thesis
- **One-sentence thesis:** A clarifying agent should treat each reply, including a non-answer, as evidence about the value of further interaction. It should choose among asking, answering, conditional answering and abstaining by Bayesian lookahead over a small joint belief on (intent, answer propensity, conditional error).
- **Smallest adequate intervention:** it changes only the reply model, the belief update and the terminal menu of an existing VoI/EVPI agent.
- **Timely:**
  - Simulated users are over-cooperative (Ask2Decide: 43% vs 7% withholding).
  - VoI clarifiers are being deployed.
  - LLM readers make the language → observation interface practical.

## Contribution Focus
- **Dominant:** reply-history-aware communication decisions (RA-VoI). The evidence to provide is that updating the user's answer propensity causes useful action changes (ask → conditional / answer), lowering decision cost beyond a tuned fixed noisy channel and an update-off control, with the same action menu.
- **Supporting (explanatory structure):**
  - **Lemma A (ideal NULL gate, one step, per question, common belief and menu):** VoI(q) = E[s]·G_q, where G_q = R(p) − E_{r|answered,q}[R(p^{q,r})] and R is the Bayes risk over the full terminal menu. The agent stops iff max_q [E[s]G_q − c(q)] ≤ 0. Nominal VoI over-asks on q iff E[s]G_q ≤ c(q) < s_nom·G_q^nom.
  - **Corollary 1 (controlled one-step switch):** let τ = min_{q: G_q>0} c(q)/G_q. With the same (θ, η)-belief and menu, a perfect NULL gate, another question still permitted, and the best terminal action conditional, one NULL flips ask → conditional iff a/(a+b+1) ≤ τ < a/(a+b).
- **Credited, not claimed:** the Beta/abstention factorisation (BALAF, BA-POMDPs), benchmarks, RL, calibrated severe-error guarantees.

## Proposed Method (proposed model; the current code implements the erasure-only special case)
- **User model:** a persistent user with s ~ Beta(a₀, b₀) and η on the grid {0, 0.05, 0.15, 0.3}.
  - K(NULL) = 1−s
  - K(g_q(θ)) = s(1−η)
  - K(other label) = sη/(m−1)
- **Reader:** an LLM maps each free-text reply to r ∈ labels ∪ {NULL}. The likelihood is s·A_r(θ,η) + (1−s)·N_r, where A_r = Σ_{y≠NULL} K_η(y|θ,q)·C(r|y) and N_r = C(r|NULL). The confusion C is measured on dev replies with gold classes.
- **Belief:** p_t(s,θ,η) = Σ_{k≤t} W_{t,k}(θ,η)·Beta(s; a₀+k, b₀+t−k).
  - W is a joint table over (component, θ, η), normalised jointly.
  - Branches with equal answer count k merge, so there are ≤ t+1 components.
  - With a perfect NULL gate this reduces to Beta(a₀+n_ans, b₀+n_null)·p(θ,η).
- **Action menu (identical for all compared policies):**
  - answer a;
  - conditional answer (cover set S, fallback), with burden c_cond·(|S|−1) charged on **all** intents;
  - abstain;
  - ask q from the base agent's candidates.
- **Conditional execution contract:**
  - *Text-answer environments:* the user reads their own branch. The judge scores only the branch matching the user's intent.
  - *Tool-execution environments:* branch selection is one extra user turn that goes through the same channel K, with its cost and errors charged.
  - In both cases the scorer never uses hidden intent to pick a branch.
- **Rule:** Bayesian lookahead to depth min(2, T−t) with a receding horizon and question budget T=3. The claim is a truncated-lookahead Bayesian policy; the exact H=T=3 sandbox solution is the reference.
- **Priors:** (a₀, b₀, π(η)) are fit by EM / marginal likelihood under the same mixture likelihood on dev dialogues.
- **Cooperative constraint:** the prior strength λ is selected on dev by min_λ C_pop(π_λ) s.t. C_coop(π_λ) ≤ 1.02·C_coop(nominal VoI). The best fixed comparator is selected under the same constraint, and both are frozen before test.
- **Diagnostics (always reported):** a minimax-regret variant, and the path-dependent conditional burden.

## Claim-Driven Validation
- **C1 (anchor):** under persistent unreliable users (μ ∈ {0, 0.1, 0.2}), RA-VoI lowers decision cost vs nominal VoI / SAGE / ClarifyAgent and vs the frozen dev-selected fixed channel. It meets the 2% cooperative constraint, and does not get there by asking or abstaining more (reported via a cost decomposition).
- **C2 (mechanism):**
  - (a) adaptive vs update-off (s frozen, η/θ updated) vs dev-selected fixed vs oracle;
  - (b) a 2×2 of {adaptive, fixed} × {conditional menu on, off}, reporting both complementary and substitutive regions;
  - (c) a switch diagnostic: adaptive vs update-off at the same post-NULL history and remaining budget, excluding budget-forced stops, read against Corollary 1.
- **Pipeline:**
  1. Sandbox: joint η and reader mixture with an enumeration test; rerun A5 under the uniform burden.
  2. ClarifyBench_A, 1 backbone, with measured reader confusion: the adaptation comparison, plus the conditional pilot if the selection-turn contract is implementable.
  3. A text-answer environment (AskBench or OR-Clarify) for the conditional-response pilot.
  4. A held-out persona family.

## Path to READY (reviewer, round 3)
1. Implement the corrected specification and pass the tiny enumeration check.
2. Implement a valid conditional execution.
3. Run the matched comparison that demonstrates the mechanism.
4. Produce evidence meeting the anchor: ≥10% against the strongest named baseline, cooperative non-inferiority, and three environments.

A narrower result is still a useful paper, but must be labelled as a revised claim.
