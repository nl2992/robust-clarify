# Round 1 Refinement

## Problem Anchor
- **Bottom-line problem:** An LLM agent must choose among answering, asking a clarifying question, giving a conditional answer, or abstaining. It has to do this when its belief about the user's intent *and* its model of how the user will reply (the response channel K) are both unreliable.
- **Must-solve bottleneck:** VoI/EVPI clarification policies (Dong et al. ACL 2026; SAGE-Agent ACL Findings 2026) score questions with the agent's own cooperative reply model. When real users give non-answers or wrong answers, these policies over-ask and pay more total decision cost. The standard robust fix (max–min over a channel set) removes asking entirely.
- **Non-goals:** a new benchmark; post-training or RL of the LLM; modelling *why* users are unreliable (psychology); open-ended question generation (we reuse the question generator of the base agent); heavy POMDP theory for its own sake.
- **Constraints:** ACL 2027 (Dialogue & Interactive Systems). API LLMs only, with no GPU training. CPU sandbox. About 40% of one researcher's effort. Data: ClarifyBench (local), AskBench/OR-Clarify (HF, fetched locally), RegretBench personas (GitHub). There is no human study unless it is cheap.
- **Success condition:** On at least 3 environments, under reply channels the policy was not tuned on (independent persona simulators), the method shows (a) ≥10% lower end-to-end decision cost than the strongest of nominal VoI / SAGE / ClarifyAgent, (b) no loss (non-inferiority) when users are cooperative, and (c) the gain does not come from simply asking more or abstaining more.

## Anchor Check
- **Original bottleneck:** VoI with a cooperative reply model over-asks on unreliable users, and max–min robustness under-asks.
- **Why the revised method still addresses it:** it still replaces the cooperative reply model with one learned from this user's replies, and it keeps misleading replies in scope through the conditional-error parameter η. That answers the reviewer's drift warning: we do not reduce to truthful-or-NULL.
- **Reviewer suggestions rejected as drift:** none. We note the reviewer's point that we leave the intent estimator unchanged. Intent-prior misspecification (PLAN E4) stays a secondary stress test and is not claimed as solved.

## Simplicity Check
- **Dominant contribution after revision:** one coherent decision rule, Reliability-Adaptive VoI (RA-VoI). It is Bayes-optimal lookahead (horizon ≤ 2 by default) on the joint belief over (intent θ, conditional error η) × answer propensity s, using a population prior and an explicit reader confusion model.
- **Components removed or merged:** the minimax-regret hedge is removed from the main method; it is now a single ablation. The "E[VoI] over channels" diagram is deleted. Impatience/decay and covariates are removed from the main method. The collapse result and over-asking bound are demoted to one exposition lemma. RC-5 calibration is moved out of scope.
- **Reviewer suggestions rejected as unnecessary complexity:** none. All of the reviewer's suggestions simplified the method.
- **Why the remaining mechanism is the smallest adequate route:** one parameter (s) adapts within the dialogue, one (η) is a small grid learned at population level and refined jointly with θ, and planning is exact on a small state. Removing s-adaptation reduces it to the fixed full-channel baseline. Removing η reduces it to truthful-or-NULL, which drops the misleading-user problem.

## Changes Made
### 1. Observation model reparameterised (reviewer item 1, CRITICAL)
- **Reviewer said:** NULL counts identify s = ρ+μ, not ρ. Independent Beta priors also put mass on ρ+μ > 1.
- **Action:** new channel. For m labels: K(NULL) = 1−s; K(g_q(θ)) = s(1−η); K(other ℓ) = sη/(m−1). s ∈ [0,1] is answer propensity, and η ∈ [0, (m−1)/m) is the conditional error rate.
- **Reasoning:** this is the reviewer's own parameterisation, and it is valid by construction.
- **Impact:** NULL is evidence about the *user* only, while answers are evidence about both θ and η.

### 2. One coherent belief state and decision rule (items 2 and 4, CRITICAL)
- **Reviewer said:** the marginal-product state loses information; E_K[VoI] ≠ VoI under hidden K; the regret rule is unspecified and can itself choose never-ask.
- **Action:** the state is (p(θ, η), Beta(a, b) on s) with s independent of (θ, η) and persistent per user. This independence is exact under the model, since NULL carries no information about (θ, η) and s does not enter the label likelihood once a reply is non-NULL. The rule is exact Bayes lookahead on this state with predictive reply probabilities. The regret variant is now one ablation with stated comparator, policy class and replanning semantics.
- **Impact:** a single algorithm, which we implement next to `dp.py` (it does not replace it).

### 3. Claims narrowed to implementation lemmas (items 3 and 5)
- **Action:**
  - Lemma A (one-step over-asking): the exact one-step VoI is E[s]·VoI_ans(q; p(θ,η)). Nominal VoI asks iff VoI_ans(q; η=0) > c, so it over-asks exactly when E[s]·VoI_ans(q; p) ≤ c < VoI_ans(q; η=0).
  - Lemma B (state sufficiency): (p(θ,η), a, b) is sufficient under stationary persistent channels.
  - The max–min collapse is stated as a remark with its assumptions (the admissible set contains a channel uninformative for every question and history).
  - Exactness claims about `dp.py`'s rectangular recursion are withdrawn. The reviewer gave a horizon-1 counterexample (5.86 < 6.5), so that recursion is labelled a conservative surrogate.
- **Impact:** honest scope. The contribution now rests on the decision rule plus evidence, not on theorems.

### 4. Validation fixed (item 6, CRITICAL)
- **Action:**
  - Persistent users: each dialogue samples one (s, η) from the population. The per-turn averaging in `MixtureChannel` is a bug to fix before any further sandbox runs.
  - The fixed full-channel baseline is now mandatory: dev-estimated (s̄, η̄) held fixed, with the same reader, candidates, losses and horizon.
  - The core comparison is adaptive vs prior-only vs fixed full-channel vs oracle. The horizon-1 coincidence is used as a sanity check.
  - Non-inferiority margin under cooperative users: 2% of decision cost, paired bootstrap 95% CI.
  - Benchmarks are gated on a sandbox win.
- **Impact:** this isolates "learning from this user's replies" as the cause of any gain.

### 5. Language interface made explicit (items 2 and modernization)
- **Action:**
  - A finite adapter per environment: intents = ≤ 8–16 clustered interpretations; questions = the base agent's candidates, each with an LLM-assigned label partition g_q(θ); terminal actions = answer-per-intent, conditional answer, abstain; losses from the environment's scorer.
  - The reader outputs r ∈ labels ∪ {NULL} with an explicit confusion matrix C(r | y), estimated on dev dialogues where the simulator's true reply class is known. The likelihood used is Σ_y K(y|θ)C(r|y).
  - Partial answers ("probably X") map to a label with C learned from data, so they do not automatically become NULL.

### 6. Budget cut (simplification 3)
- **Action:** one environment (ClarifyBench_A, programmatic scoring) and one backbone until the sandbox gate and a first benchmark gate both pass. Then add a second environment and up to 3 backbones.

## Revised Proposal

# Research Proposal: The Silent Half of Value of Information: Learning User Reliability for LLM Clarification

### Problem Anchor
(verbatim, above)

### Technical Gap
VoI/EVPI clarifiers score a question by how much a *truthful* answer would improve the final decision. The exact value under an unreliable user is E[s]·VoI_ans, where VoI_ans already discounts conditional error η. Nominal VoI therefore over-asks whenever E[s]·VoI_ans ≤ c < VoI_perfect. In the Phase-1 sandbox this costs +22.5% at ρ=0.2 and +31.0% at μ=0.1.

The two cheap fixes both fail:
- A *global* pessimistic constant under-asks on reliable users.
- Max–min robustness over any set containing an uninformative channel never asks. In the sandbox it is exactly the never-ask cost (12.86) at every grid point, against 10.5–11.1 for the oracle when μ ≤ 0.2.

User reliability varies across users and persists within a dialogue. One of its two components, answer propensity, is revealed by NULL replies; the other, conditional error, can only be learned at population level and through consistency with the intent belief. Prompted persona forecasting (ClarifyAgent) re-estimates cooperativeness but does not feed it into a value calculation.

### Method Thesis
- **One-sentence thesis:** Replace the cooperative reply model in VoI clarification with a two-parameter user model. Answer propensity s is learned online from this user's non-answers, and conditional error η is calibrated at population level and refined jointly with intent. Plan exactly over this small joint belief.
- **Smallest adequate intervention:** it changes only the reply model and the belief update of an existing VoI/EVPI agent, with exact planning on a ≤ 16 × 4 × Beta state.
- **Timely:** 2026 benchmarks show simulated users are over-cooperative (Ask2Decide: 43% vs 7% withholding), and VoI clarifiers are being deployed. LLMs make the reply → observation interface feasible.

### Contribution Focus
- **Dominant:** RA-VoI, the decision rule above, as a drop-in for VoI/EVPI agents, and evidence that per-user adaptation beats an equally informed fixed noisy channel.
- **Supporting (analysis/exposition):** Lemma A, which quantifies nominal over-asking and is used to predict *where* gains appear; and the max–min remark explaining why robustness-as-usual fails here.
- **Non-contributions:** benchmarks; RL; calibrated severe-error guarantees; general robust POMDP theory.

### Proposed Method
**Model.** Stationary persistent user u with (s_u, η_u) drawn from a population prior. The prior is π(s) = Beta(a₀, b₀), fit by beta-binomial maximum likelihood on dev-dialogue NULL counts, and π(η) on a grid {0, 0.05, 0.15, 0.3}, fit by EM on dev dialogues with simulator ground truth.

**Belief.** p_t(θ, η) and Beta(a_t, b_t).
- After NULL: (θ, η) is unchanged and b ← b+1.
- After label r: p(θ,η) ∝ p(θ,η)·Σ_y K_η(y|θ,q)C(r|y), and a ← a+1.

**Predictive.** P(NULL) = b/(a+b). P(r) = (a/(a+b))·Σ_{θ,η} p(θ,η)Σ_y K_η(y|θ,q)C(r|y).

**Rule.** Exact Bayes lookahead to horizon H ≤ 2 (3 in the sandbox) over {answer a, conditional answer, abstain, ask q}, with receding-horizon replanning after each real reply.

**Ablation-only robust variant.** Replace π(η) by a worst case over the η grid of the lookahead regret relative to the η-oracle with the same s-belief. Policies are deterministic, with replanning after each reply. It is reported only if it helps.

**Adapter.** As described in change 5. The LLM samples 20 interpretations, clusters them to ≤ 16 intents, labels each candidate question's partition, and reads replies.

**Failure modes.**
- Reader confusion: ablate with gold reply classes.
- Prior transfer across simulator families: report the fixed-channel and oracle gaps, using held-out persona families.
- No headroom where the oracle ≈ never-ask: claim non-inferiority there only.

**Novelty vs closest work.**
- Dong et al. and SAGE: cooperative K, no reply-model learning.
- ClarifyAgent: re-estimates persona by prompting, with no value calculation.
- BA-POMDPs (Ross et al. 2011) and minimax-regret planning (Rigter et al. 2021) are generic. We claim the clarification-specific decomposition (NULL→s, answers→(θ,η)) that makes exact planning cheap with an LLM interface, plus the empirical result. We do not claim the inference machinery.

### Claim-Driven Validation Sketch
- **C1 (anchor):** RA-VoI lowers decision cost under unreliable *persistent* users, with non-inferiority (2% margin) under cooperative users.
  - Baselines: nominal VoI, SAGE EVPI, ClarifyAgent, max–min, fixed full-channel, oracle.
  - Data: sandbox → ClarifyBench_A with a channel-wrapped simulator → one held-out persona family.
- **C2 (mechanism):** the gain over the fixed full channel comes from per-user s-adaptation.
  - Ablations: adaptive vs prior-only vs fixed full-channel vs oracle, under heterogeneous persistent populations.
  - Expected: no gain at H=1 (sanity check); a gain that grows with population heterogeneity.

### Experiment Handoff Inputs
- **Must-prove:** C1, C2.
- **Must-run ablations:** adaptation off; η removed (μ=0 assumed); reader → gold; robust-regret variant.
- **Datasets:** sandbox, ClarifyBench_A, RegretBench/ClarifyMT personas.
- **Highest-risk assumptions:** (1) enough between-user heterogeneity in s that adaptation pays off; (2) reader confusion is stable across simulators; (3) headroom exists on ClarifyBench.

### Compute & Timeline
- GPU 0.
- Stage 1 sandbox: CPU only.
- Stage 2: ClarifyBench_A × 1 backbone × 7 policies × 214 tasks × ~6 calls ≈ 9k calls.
- Expand only after both gates pass.
- Timeline: 1 wk sandbox, 2 wk ClarifyBench, 1–2 wk expansion, 1 wk writing.
