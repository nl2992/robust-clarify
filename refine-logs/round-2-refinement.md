# Round 2 Refinement

## Problem Anchor
- **Bottom-line problem:** An LLM agent must choose among answering, asking a clarifying question, giving a conditional answer, or abstaining. It has to do this when its belief about the user's intent *and* its model of how the user will reply (the response channel K) are both unreliable.
- **Must-solve bottleneck:** VoI/EVPI clarification policies (Dong et al. ACL 2026; SAGE-Agent ACL Findings 2026) score questions with the agent's own cooperative reply model. When real users give non-answers or wrong answers, these policies over-ask and pay more total decision cost. The standard robust fix (max–min over a channel set) removes asking entirely.
- **Non-goals:** a new benchmark; post-training or RL of the LLM; modelling *why* users are unreliable (psychology); open-ended question generation (we reuse the question generator of the base agent); heavy POMDP theory for its own sake.
- **Constraints:** ACL 2027 (Dialogue & Interactive Systems). API LLMs only, with no GPU training. CPU sandbox. About 40% of one researcher's effort. Data: ClarifyBench (local), AskBench/OR-Clarify (HF, fetched locally), RegretBench personas (GitHub). There is no human study unless it is cheap.
- **Success condition:** On at least 3 environments, under reply channels the policy was not tuned on (independent persona simulators), the method shows (a) ≥10% lower end-to-end decision cost than the strongest of nominal VoI / SAGE / ClarifyAgent, (b) no loss (non-inferiority) when users are cooperative, and (c) the gain does not come from simply asking more or abstaining more.

## Anchor Check
- **Original bottleneck:** cooperative reply models over-ask; max–min under-asks.
- **Why the revised method still addresses it:** the method now centres on the *communication decision itself*. It switches between asking, answering, conditional answering and abstaining as this user's replies reveal how much further interaction is worth. Misleading replies stay in the implemented model (η) and in the decisive experiment, as the reviewer warned.
- **Reviewer suggestions rejected as drift:** none.

## Simplicity Check
- **Dominant contribution after revision:** *history-dependent communication decisions*. One Bayesian policy uses the reply history (non-answers and answers) to decide when to stop asking and what to do instead, with conditional answers as the action that makes stopping safe.
- **Components removed or merged:** regret variants are moved to diagnostics (reported either way). No new modules: the reader correction extends the existing belief state to a ≤ (t+1)-component Beta mixture.
- **Reviewer suggestions rejected as unnecessary complexity:** none.
- **Why it is still the smallest route:** one belief state, one lookahead rule, one action menu shared by every compared policy.

## Weakness → Resolution Log (round 2)
| # | Raised by reviewer (priority) | Resolution in this round | Type |
|---|---|---|---|
| W1 | Reader confusion C(r\|y) over labels∪NULL breaks the Beta×p(θ,η) factorisation and the count update (CRITICAL) | State the exact general-reader posterior as a mixture p_t(s,θ,η)=Σ_{k≤t} W_{t,k}(θ,η)·Beta(s; a₀+k, b₀+t−k), branching over latent answered/NULL status and merging branches with equal answer counts (≤ t+1 components, i.e. ≤ 4 after 3 replies). The factorised form is kept as the *perfect-NULL-gate* special case, and Lemma A is restated as an ideal-gate lemma. The planner uses full predictive probabilities with general C. Add a unit test against brute-force enumeration on a tiny problem. | method adjustment |
| W2 | Joint η inference not implemented; `adaptive.py` is erasure-only (CRITICAL) | η-grid inference joint with θ is scheduled as the first Stage B item (tracker R013), with the enumeration test. Claims are scoped to "erasure-only evidence so far" until it lands. | narrowed scope + plan |
| W3 | Lookahead depth vs dialogue budget unspecified (CRITICAL) | Lookahead H=2 with receding horizon, total dialogue budget T=3 questions in the sandbox and T=3 on ClarifyBench (SAGE's typical range). We claim "truncated-lookahead Bayesian policy", not full-episode optimality, and report H=T=3 exact as the sandbox reference. | reframed claim |
| W4 | Contribution sits on Bayesian factorisation, which BALAF (Bayesian Active Learning with Abstention Feedbacks) already uses (CRITICAL positioning) | Credit BALAF and BA-POMDPs explicitly for the machinery. The contribution is reframed to the **communication decision**: the consequence-sensitive choice among ask / answer / conditional answer / abstain under misleading replies with a language interface. The headline phenomenon is the **history-driven ask→conditional switch** (Corollary 1 below). | reframed claim |
| W5 | Fixed-channel comparator too weak: the population mean is not the best constant; the exhibited ρ=0.44 constant reduces the adaptive gain to 3.6% (CRITICAL) | (i) The **dev-selected fixed full channel** becomes the primary comparator: sweep (s, η) on dev for decision cost and freeze it. (ii) An **update-off control** with the same population prior and no online s-update. (iii) Report all three (population mean, nominal, dev-selected) so the gain is not inflated. The A6 prior is labelled "known synthetic population", and a dev-estimated prior is added. | added controls |
| W6 | Adaptation (A6) and conditional answers (A5) never tested together; they may substitute rather than reinforce (CRITICAL) | New decisive 2×2: {adaptive, dev-selected fixed} × {conditional menu on, off}, under misleading replies μ ∈ {0, 0.1, 0.2}, with the same reader, candidates, losses and horizon. We *report the operating region* where adaptation adds value on top of conditional answers, and where cheap conditional answers absorb it. Either outcome is informative. | added ablation |
| W7 | Conditional-answer penalty charged only when the true intent is in the cover set, so a correct fallback is free (IMPORTANT) | Charge the conditional burden c_cond·(k−1) on **all** intents (it represents response length/reading cost), with the current path-dependent version as an ablation. Only conditional responses that the answerer can realise and the environment can score are allowed (on ClarifyBench: tool calls with a branching argument are not scorable, so a conditional answer there means "answer for top-k with an explicit if-clause", scored as success if the true branch is executed). | method adjustment |
| W8 | Cooperative users: +3.5% vs the 2% non-inferiority bar, and a tighter prior will not obviously close it (IMPORTANT) | Treat the prior strength (a₀+b₀) and the fixed-vs-adaptive trade-off as a **dev-selected Pareto choice**. Sweep it on dev, plot the population-cost vs reliable-user-cost frontier, and freeze the point that meets the 2% margin. The claim is restated as *Pareto dominance over every fixed channel on (population cost, cooperative-user cost)*. If no frozen point meets 2%, the claim is the frontier plus the smallest achievable margin, stated explicitly. | reframed claim + selection procedure |
| W9 | Language/noisy-reader generalisation untested (IMPORTANT) | Pilot one environment (ClarifyBench_A) and one backbone after W1/W5/W6. Measure reader confusion on 300 simulator replies with gold classes, and check that the mechanism survives measured confusion before any expansion. | plan |
| W10 | Lemma A threshold should use s_nominal·G_nominal (the nominal planner uses s=0.9); "over-asks exactly" is one-step per-question only (MINOR→correctness) | Restated (below), with stopping characterised through max_q [E[s]G_q − c(q)]. | correction |
| W11 | Stale numbers, the A4 convexity claim violated at ρ̂=0.75, the robust-exactness paragraph left in `dp.py`, regret ablation reported only if it helps (MINOR) | The proposal now uses the Stage A numbers only. Convexity is replaced by "excess grows with the overestimate; not convex at ρ̂=0.75". The `dp.py` docstring fix is tracker R014 (this run makes no code edits). The regret ablation is reported regardless. | synchronised |

## Revised Proposal

# Research Proposal: When to Stop Asking: Reply-History-Aware Communication Decisions for LLM Clarification

### Technical Gap
VoI/EVPI clarifiers value a question by the decision gain from a cooperative answer. In the Stage A sandbox (8 intents, 3 yes/no questions, horizon 3), nominal VoI over-asks: **+25%** decision cost at ρ=0.2, **+15%** at (ρ=0.7, μ=0.1) and **+39%** at μ=0.2. Max–min robustness and minimax regret over plug-in planners both sit near never-ask (minimax regret is only 9% better than never-ask in worst-case regret).

The missing piece is that the *reply history* is evidence about how much further interaction is worth, and the right response to that evidence is often not "ask again" or "guess" but a **conditional answer** (A5: conditional answers cut oracle cost by 28–63%). Abstention-aware Bayesian active learning (BALAF) learns response propensity for *labelling*. It does not make consequence-sensitive choices among asking, answering, conditional answering and abstaining. Prompted persona forecasting (ClarifyAgent) re-estimates cooperativeness without a value calculation.

### Method Thesis
- **One-sentence thesis:** A clarifying agent should treat each reply, including a non-answer, as evidence about the value of *further* interaction. It then chooses among asking, answering, conditional answering and abstaining by Bayesian lookahead over a small joint belief on (intent, answer propensity, conditional error).
- **Smallest adequate intervention:** it changes the reply model, the belief update and the terminal menu of an existing VoI/EVPI agent. Question generation and answering are reused.
- **Timely:** simulated users are over-cooperative (Ask2Decide: 43% vs 7% withholding), VoI clarifiers are being deployed, and LLM readers make the language → observation interface practical.

### Contribution Focus
- **Dominant:** reply-history-aware communication decisions (RA-VoI), and evidence that the history-driven switch from asking to conditional answering lowers decision cost against a dev-selected fixed noisy channel with the same action menu.
- **Supporting:**
  - Lemma A (ideal NULL gate): VoI(q) = E[s]·G_q, where G_q = R(p) − E_{r|answered,q}[R(p^{q,r})] and R is the Bayes risk over the full terminal menu. The agent stops iff max_q [E[s]G_q − c(q)] ≤ 0. Nominal over-asks on question q, *at a common belief and menu, one step*, iff E[s]G_q ≤ c(q) < s_nom·G_q^nom.
  - Corollary 1 (switch): with one question left and the best terminal action conditional, one NULL flips ask → conditional iff a/(a+b+1) ≤ c(q)/G_q < a/(a+b). The intent belief does not move, only the value of interaction does.
- **Non-contributions:** the Beta/abstention factorisation (credited to BALAF / BA-POMDPs); benchmarks; RL; calibrated severe-error guarantees.

### Proposed Method
- **Model:** a persistent user with s ~ Beta(a₀, b₀) and η on the grid {0, 0.05, 0.15, 0.3}. K(NULL) = 1−s; K(g_q(θ)) = s(1−η); K(other) = sη/(m−1).
- **Reader:** an LLM maps the reply to r ∈ labels ∪ {NULL} with confusion C(r|y), estimated on dev replies with gold classes.
- **Belief (general reader):** the mixture p_t(s,θ,η) = Σ_{k≤t} W_{t,k}(θ,η)·Beta(s; a₀+k, b₀+t−k). An update branches over latent answered/NULL status, weighting each branch by C, and merges equal-k branches. With a perfect NULL gate it reduces to Beta(a₀+n_ans, b₀+n_null)·p(θ,η).
- **Action menu (shared by all compared policies):**
  - answer a;
  - conditional answer (cover set S, fallback a), with burden c_cond·(|S|−1) on all intents and a scorable form only;
  - abstain;
  - ask q from the base agent's candidates.
- **Rule:** Bayesian lookahead with H=2 and receding horizon, under a total question budget T=3.
- **Priors:** (a₀, b₀) and the η-prior are fitted on dev dialogues, by beta-binomial maximum likelihood on reader-corrected counts and EM on η. The prior strength is chosen on dev from the Pareto frontier (W8) and frozen.
- **Diagnostics:** the minimax-regret variant and the path-dependent conditional penalty, both always reported.

### Claim-Driven Validation Sketch
- **C1 (anchor):** RA-VoI beats nominal VoI / SAGE / ClarifyAgent and the dev-selected fixed full channel on decision cost under persistent unreliable users with μ ∈ {0, 0.1, 0.2}. It Pareto-dominates fixed channels on (population cost, cooperative-user cost), with the frozen point within a 2% cooperative margin.
- **C2 (mechanism):** the gain comes from history-dependent decisions.
  - (a) Adaptive vs update-off (same prior) vs dev-selected fixed vs oracle.
  - (b) A 2×2 of {adaptive, fixed} × {conditional menu on, off}, which maps where adaptation adds value on top of conditional answers.
  - (c) The switch rate: the fraction of dialogues where a NULL triggers ask→conditional, compared against Corollary 1's prediction.
- **Pipeline:** sandbox (exact H=T=3 reference), then ClarifyBench_A with one backbone and measured reader confusion, then a held-out persona family.

### Experiment Handoff Inputs
- **Must-prove:** C1, C2.
- **Must-run:**
  - η-joint inference and reader mixture, with enumeration tests;
  - dev-selected fixed channel and update-off control;
  - the 2×2 conditional menu study under μ > 0;
  - the Pareto prior-strength selection;
  - the reader confusion measurement.
- **Highest-risk:** conditional answers may absorb most of the adaptive gain; cooperative non-inferiority; whether realisable conditional answers on ClarifyBench preserve the A5 savings.

### Compute & Timeline
- GPU 0. Sandbox on CPU.
- ClarifyBench_A pilot: about 9k API calls with one backbone.
- Expand only after the C2 sandbox gate and the pilot pass.
