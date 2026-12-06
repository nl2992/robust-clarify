# Research Proposal: Asking Users Who Don't Answer: Reliability-Adaptive Value of Information for LLM Clarification

## Problem Anchor
- **Bottom-line problem:** An LLM agent must choose among answering, asking a clarifying question, giving a conditional answer, or abstaining. It has to do this when its belief about the user's intent *and* its model of how the user will reply (the response channel K) are both unreliable.
- **Must-solve bottleneck:** VoI/EVPI clarification policies (Dong et al. ACL 2026; SAGE-Agent ACL Findings 2026) score questions with the agent's own cooperative reply model. When real users give non-answers or wrong answers, these policies over-ask and pay more total decision cost. The standard robust fix (max–min over a channel set) removes asking entirely.
- **Non-goals:** a new benchmark; post-training or RL of the LLM; modelling *why* users are unreliable (psychology); open-ended question generation (we reuse the question generator of the base agent); heavy POMDP theory for its own sake.
- **Constraints:** ACL 2027 (Dialogue & Interactive Systems). API LLMs only, with no GPU training. CPU sandbox. About 40% of one researcher's effort. Data: ClarifyBench (local), AskBench/OR-Clarify (HF, fetched locally), RegretBench personas (GitHub). There is no human study unless it is cheap.
- **Success condition:** On at least 3 environments, under reply channels the policy was not tuned on (independent persona simulators), the method shows (a) ≥10% lower end-to-end decision cost than the strongest of nominal VoI / SAGE / ClarifyAgent, (b) no loss (non-inferiority) when users are cooperative, and (c) the gain does not come from simply asking more or abstaining more.

## Technical Gap
Current pipeline: b(θ) comes from sampled interpretations, and K̂(y|θ,q) is the LLM's predicted reply "if θ were true". The policy picks argmax_q VoI(q) − c(q) and stops when this is ≤ 0. The failure point is that the value of a question scales with the probability that the reply is informative. K̂ fixes that probability near 1, so every question looks worth asking.

Phase-1 sandbox (8 intents, 3 yes/no questions, horizon 3, ask cost 2, wrong-answer loss 20; `experiments/figures/fig1_overasking.csv`):
- Under truthful-or-NULL replies with true ρ = 0.2, nominal VoI (assuming ρ = 0.9) always asks 3 questions. Its cost is 15.75 vs 12.86 for the oracle (never ask), which is **+22%**.
- With misleading replies at μ = 0.1, nominal costs 13.73 vs 10.48 for the oracle that knows K, which is **+31%**.
- **Max–min robust DP** over ρ ∈ [0.2, 0.9] (or ρ ∈ [0.5, 0.9], μ ∈ [0, 0.3]) never asks. Its cost is 12.86 at every grid point. That is safe, but it forfeits the 1.4–2.4 cost units the oracle gains by asking when users are reasonably reliable.

Why naive fixes fail:
- Lowering a global ρ̂ trades over-asking on bad users for under-asking on good ones.
- Prompting the LLM to "consider whether the user will answer" (ClarifyAgent's Forecaster) has no value calculation behind it.
- Max–min robustness is dominated by the worst channel in the set, and that channel makes every question worthless.

The missing mechanism is that **reliability is not a fixed nuisance to be hedged; it is partly observable from the dialogue.** A NULL/hedged reply is visible. A misleading reply is not directly visible, but it shows up as inconsistency across answers and with the prior.

## Method Thesis
- **One-sentence thesis:** Clarify with the value of information computed under a *learned, per-user posterior over the response channel*. The posterior combines a population prior over reliability with the user's own non-answers in this dialogue, and the policy hedges only the reliability component that the dialogue cannot reveal, using regret rather than worst-case cost.
- **Smallest adequate intervention:** it replaces one input to an existing VoI/EVPI policy (K̂ becomes E[K | dialogue] plus a regret hedge). The question generator, belief estimator and answerer are reused unchanged.
- **Why timely:** LLM agents are being deployed with VoI/EVPI-style ask policies (SAGE, Dong et al.), and 2026 benchmarks (RegretBench, ClarifyMT, Ask2Decide) document that simulated users are over-cooperative. The LLM is also what makes reading reliability signals from free-text replies possible.

## Contribution Focus
- **Dominant contribution:** Reliability-Adaptive VoI (RA-VoI), a drop-in replacement for the reply model in VoI/EVPI clarification. It plans over the joint belief on (intent, reliability), with a population prior learned by empirical Bayes and a minimax-regret hedge over the unidentifiable misleading rate.
- **Supporting contribution (analysis):** (i) the *collapse result*: under any channel set containing a fully uninformative channel, max–min robust clarification never asks. (ii) An over-asking bound for nominal VoI that is linear in ρ_assumed − ρ_true. (iii) A structural result: when replies are truthful or NULL, the intent posterior is ρ-free and the reliability posterior depends only on (#NULL, #answered). The Bayes-adaptive DP is therefore exact on a tiny augmented state.
- **Explicit non-contributions:** a new benchmark; RL training; the calibrated severe-error guarantee (RC-5 in PLAN.md, moved to the appendix/optional); multi-step robust DP beyond horizon 3.

## Proposed Method
### Complexity Budget
- **Frozen / reused:** the base LLM (question generation, interpretation sampling → b(θ), answer generation), and SAGE/Dong VoI scoring code paths.
- **New components (none trainable by gradient):**
  1. Reply reader: the same LLM, prompted to output (answer label or NULL/hedge, confidence). It is calibrated by isotonic regression on held-out simulator dialogues.
  2. Reliability prior: Beta(α, β) over ρ and a small grid/Beta over μ. It is fit by empirical Bayes (marginal likelihood) on logged dialogues from a *development* simulator family, with an optional covariate (task domain).
- **Intentionally not used:** RL fine-tuning of the asker; learned neural user models; a full robust POMDP over arbitrary KL balls; conformal/LTT calibration in the main method.

### System Overview
```
user query ──> LLM samples interpretations ──> b(θ)
                                               │
dialogue so far ──> reply reader ──> (labels, NULL flags, conf) ──> posterior p(ρ, μ | dialogue)
                                               │
for each candidate q (from base agent):        ▼
   RA-VoI(q) = E_{ρ,μ ~ p}[ VoI(q; b, K_{ρ,μ}) ]  − regret hedge over μ  − c(q)
                                               │
action = argmin over {answer, conditional answer, abstain, ask q*}  (horizon ≤ 3 lookahead DP)
```

### Core Mechanism
- **Channel family:** K_{ρ,μ}(y|θ,q) gives the truthful label with prob. ρ, a uniform wrong label with prob. μ, and NULL with prob. 1−ρ−μ. Impatience is ρ_t = ρ·δ^t (as in `channels.py`).
- **Belief state:** (b(θ), p(ρ,μ)). After a reply y to q:
  - p(θ,ρ,μ | y) ∝ b(θ) p(ρ,μ) K_{ρ,μ}(y|θ,q).
  - With μ = 0 this factorises: a NULL leaves b unchanged and multiplies p(ρ) by (1−ρ); an answer conditions b on the label and multiplies p(ρ) by ρ. The sufficient statistic is then (b, n_null, n_ans).
- **Decision rule:** a finite-horizon (≤ 3) Bayes-adaptive DP on this state, which extends `dp.py`. For μ, which a single dialogue cannot identify, choose the action minimising max over μ ∈ [0, μ̄] of [V_π(μ) − V*(μ)] (minimax regret relative to the μ-oracle). Using regret rather than cost is what prevents the collapse to never-ask.
- **Why this is the main novelty:** it is the clarification-specific structure (observable NULLs make ρ learnable within 1–3 turns; μ is hedged by regret) that turns a textbook Bayes-adaptive/robust POMDP into a cheap, exact drop-in for LLM VoI agents.

### Modern Primitive Usage
- **LLM as reply reader:** it maps a free-text reply to the channel's observation alphabet (label / NULL / hedge with confidence), which is the interface between language and the decision model. Without it, the method only applies to multiple-choice replies.
- **LLM as belief and question source:** reused from the base agent.
- No LLM is used as a planner. Planning is exact DP on a small state, which is the point.

### Integration
RA-VoI wraps the base agent's ask/answer decision. On ClarifyBench it replaces SAGE's EVPI stopping/selection rule while keeping its aspect-structured questions. On AskBench/OR-Clarify it wraps a Dong-style VoI agent. The candidate-question and answer modules are unchanged.

### Training Plan
No gradient training.
- Fit (α, β, μ̄) by empirical Bayes on development dialogues (persona family A).
- Calibrate the reply reader on 200–500 labelled replies (simulator ground truth gives the labels for free).
- Evaluate on held-out persona families B/C (RegretBench, ClarifyMT) without refitting.

### Failure Modes and Diagnostics
- **Prior mismatch across populations:** compare against the oracle-K policy and report the gap. The regret hedge bounds the damage.
- **Reply reader errors** (calling a real answer NULL): ablate with gold labels to separate reader error from policy error.
- **No headroom** (oracle ≈ never-ask, as when ρ ≤ 0.35 in the sandbox): report where asking has no value, and claim non-inferiority there.

### Novelty and Elegance Argument
- **Closest work:** Dong et al. (VoI, cooperative K, one-step); SAGE (EVPI with perfect resolution); ClarifyAgent (prompted persona forecaster); robust/Bayes-adaptive POMDPs (generic).
- **Difference:** (a) the channel is a latent learned from the dialogue, not assumed; (b) regret hedging over the unidentifiable part; (c) exactness from the NULL-observability structure. It is one mechanism (the reply model) changed in one place.

## Claim-Driven Validation Sketch
### Claim 1: RA-VoI lowers end-to-end decision cost under unreliable users without hurting cooperative users.
- **Minimal experiment:** sandbox + ClarifyBench_A + one of AskBench/OR-Clarify, with channel-wrapped simulators (ρ, μ grid) plus held-out persona simulators.
- **Baselines / ablations:** nominal VoI (Dong), SAGE EVPI, ClarifyAgent, max–min robust, fixed-ρ̂ VoI tuned on dev, oracle-K.
- **Metric:** total decision cost (loss + ask cost), with questions per task and severe-failure rate alongside.
- **Expected evidence:** RA-VoI closes most of the nominal-to-oracle gap, does not collapse like max–min, and matches nominal under oracle users.

### Claim 2: The gain comes from learning reliability within the dialogue, not from a better global constant.
- **Minimal experiment:** heterogeneous user populations (mixtures of ρ).
- **Ablations:** RA-VoI vs best fixed ρ̂; RA-VoI without the in-dialogue update (prior only); without the regret hedge (μ = 0 assumed).
- **Metric:** decision cost and the questions-asked curve after the first NULL.
- **Expected evidence:** the in-dialogue update matters most for mixed populations, and the regret hedge matters when μ > 0.

## Experiment Handoff Inputs
- **Must-prove claims:** C1, C2.
- **Must-run ablations:** in-dialogue update off; regret → max–min; reader → gold labels; fixed ρ̂.
- **Critical datasets / metrics:** ClarifyBench_A (programmatic), AskBench or OR-Clarify, RegretBench personas, and decision cost.
- **Highest-risk assumptions:** (1) LLM replies have enough NULL/hedge signal to read; (2) a population prior transfers across simulator families; (3) there is real headroom between never-ask and oracle on actual benchmarks.

## Compute & Timeline Estimate
- GPU-hours: 0 (API models).
- API cost: about 3 envs × 4 backbones × ~10 policies × ~300 tasks × ~4 calls. Run the sandbox first, then one backbone.
- Timeline: 1 week sandbox/method; 2–3 weeks benchmarks; 1 week writing.
