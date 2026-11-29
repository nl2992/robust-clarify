# Paper 4 — Implementation Plan

**Working title:** *The Risk of Asking: Robust Value of Information for LLM Clarification under Imperfect User Feedback*
**Target:** ACL 2027 main conference, Dialogue and Interactive Systems. Long paper if the theory works out, otherwise short. Effort share: ~40%.

**Research question:** how should an LLM choose between answering, asking for clarification, giving a conditional answer, or abstaining, when its belief about user intent *and* its model of how the user will reply are both unreliable?

**What's already taken:** generic VoI / EVPI clarification (Dong et al. ACL 2026; SAGE-Agent), information-gain rewards (Deng et al. ICML 2026; CIGAsk), and RL elicitation (DialogGRPO, AskBench). Ask2Decide measures the gap between humans and simulators (humans leave out the correcting fact 43% of the time vs 7% for simulators) but does not propose a robust policy. **Our angle:** policies that stay robust to a misspecified *response channel* K, plus a calibrated limit on severe errors.

---

## 0. Formal core (`src/rclarify/`)

- latent intent θ, belief b(θ), questions q, response channel K(y | θ, q), loss L(a, θ), ask cost c(q)
- actions: **answer**, **ask q**, **conditional answer** (cover several intents in one turn), **abstain/defer**
- nominal: V_stop(b) = min_a E_b L(a,θ); V_t(b) = min{ V_stop(b), min_q [c(q) + E_{y∼K_b} V_{t+1}(b_{q,y})] }
- robust: sup over (b, K) ∈ 𝓑 × 𝓚. Start with **𝓚 = a reliability band ρ ∈ [ρ_lo, ρ_hi]** (probability the reply is informative), then move to a KL / total-variation ball around the nominal channel, then to rectangular sets for the multi-step DP

| module | contents | status |
|---|---|---|
| `voi.py` | one-step VoI with an imperfect channel (informative / uninformative / misleading replies); robust one-step VoI over a ρ band | **done** (memo toy example: answer 6.0 vs ask 3.2; now rejects ρ + μ > 1) |
| `channels.py` | controlled reply channels K(y given θ, q): oracle, helpful, vague, mistaken, impatient, heterogeneous mixture; `band()` gives extreme points of a (ρ, μ) box | **done** (label-level; LLM-level wrappers for P4.3 still todo) |
| `dp.py` | finite-horizon belief DP with answer / ask / conditional answer / abstain; nominal and (θ,q)-rectangular robust; exact policy evaluation under a true channel | **done** (horizon ≤ 3, ≤ 16 intents) |
| `sandbox.py` | 2^k intents, yes/no attribute questions, asymmetric (high-stakes) losses | **done** |
| `beliefs.py` | intent beliefs from an LLM (sample candidate interpretations, then cluster and normalise), with temperature / ensemble variants | todo |
| `policies/` | RC-1 nominal VoI (Dong et al.), SAGE-style EVPI, entropy / info-gain, CLAM, ClarifyAgent-style persona inference, a prompting baseline, RC-2..RC-5 | todo |
| `calibrate.py` | Hoeffding + union bound over a policy family, then Learn-then-Test; severe-error constraint P(H_π) ≤ ε | todo |
| `envs/` | adapters: ClarifyBench (`external/ClarifyBench`), AskBench (`external/askbench`), OR-Clarify, CAmbigNQ, RegretBench personas | todo |
| `metrics.py` | total decision cost, severe-failure rate, questions per task, task success, regret vs oracle-intent policy (RegretBench definition) | partly in `dp.Evaluation` |

### Method ladder
| variant | method | objective |
|---|---|---|
| RC-1 | empirical-Bayes VoI | reproduce the strongest nominal policy (Dong et al.) |
| RC-2 | response-reliability-adjusted VoI | correct for imperfect clarification (estimate ρ, μ per user / question type) |
| RC-3 | distributionally robust VoI | protect against a misspecified response model |
| RC-4 | multi-step robust DP | optimise sequences of questions (horizon ≤ 3) |
| RC-5 | calibrated risk-constrained policy | min E[L_π + κ N_π] s.t. P(H_π = 1) ≤ ε, certified on held-out dialogues |

### Phase-1 sandbox results (re-run 2026-11-28 after the bug fixes; full write-up in `notes/stage_a_results.md`)
Setting: 8 intents, prior 0.5 on the top intent, 3 yes/no questions at cost 2, wrong answer 20 (60 for one high-stakes intent), abstain 15, horizon 3, no conditional answers (studied separately in A5). Nominal planner assumes ρ = 0.9 and μ = 0.
- **Over-asking confirmed.** At true ρ = 0.2, nominal asks 2.8 questions on average and costs 16.06 vs 12.86 for the oracle (+25%).
- **Misleading replies.** At ρ = 0.7 with μ = 0.1, nominal costs 14.27 vs 12.41 (+15%), and its severe-failure rate is 2.0% vs 0.9%.
- **Plain max-min collapses to never-ask**, and minimax regret over plug-in planners barely improves on never-ask in the worst case (6.26 vs 6.86). **Per-user adaptation is what helps:** a Bayes-adaptive planner beats an equally informed fixed-channel planner by 9.5% on a mixed population and recovers 46% of the nominal-to-oracle gap.
- *The earlier numbers (+22% / +31%) came from a version whose conditional-answer action depended on the belief. That made the DP sub-optimal and is fixed now, with a regression test.*

### Theory hooks found in the sandbox
1. With truthful-or-null replies (μ = 0), the posterior is independent of ρ. That makes the Bayes-adaptive state (b, #answers, #nulls) small and the exact Bayes-adaptive DP cheap (tested: its value equals its Bayes risk). The θ-rectangular robust recursion in `dp.py` is only a conservative heuristic, not the exact robust optimum.
2. For a convex (θ,q)-rectangular channel set, the inner max is linear in K, so only extreme points matter (`channels.band`).
3. The one-step ask threshold ρ* = c / (p_err · L) gives a closed-form over-asking region ρ_true < ρ* ≤ ρ_assumed. The aim is to generalise this to horizon H and to μ > 0.

## 1. Phases and go/no-go

### Phase 1 — Synthetic sandbox (CPU, ~1 week)
Before touching LLMs, build a fully specified sandbox: discrete intents, known loss matrices, and channel families. Show analytically and numerically that nominal VoI **over-asks** when the real ρ is lower than assumed, and measure how much robust VoI recovers. This produces the paper's "mechanism" figure and tests the DP code against ground truth.

### Phase 2 — Benchmarks and reproduction (API models)
| step | task |
|---|---|
| P4.1 | ClarifyBench and AskBench are cloned in `external/`; fetch the HF data (`python -I scripts/fetch_data.py`); confirm the OR-Clarify and CAmbigNQ sources. Write `notes/env_audit.md` covering how each scores outcomes (executable vs LLM judge). |
| P4.2 | Implement nominal VoI (Dong et al.) and a SAGE-inspired EVPI policy; reproduce one SAGE number on ClarifyBench_A as a sanity check. |
| P4.3 | Wrap each environment's user simulator with the controlled channels in `channels.py`. |
| P4.4 | Baseline decision loss over a grid of cost × reliability (E2, E3). |

**P4 checklist (first 72 hours, from the research brief)**
- [x] P4.0 Novelty check against Dong et al., SAGE-Agent and Ask2Decide → `notes/novelty.md`
- [ ] P4.1 Acquire ClarifyBench (in `external/`, 214 A-split tasks), AskBench and OR-Clarify (`uv run python -I scripts/fetch_data.py` locally; Hugging Face is blocked in the cloud sandbox) → `notes/env_audit.md`
- [ ] P4.2 Implement nominal VoI and SAGE-inspired clarification policies
- [x] P4.3a Controlled imperfect-response channels (label level, `channels.py`)
- [ ] P4.3b Wrap the LLM user simulators (ClarifyBench `llm/simulation.py`, AskBench judge) with these channels
- [ ] P4.4 Baseline decision loss across reliability × cost regimes
- [x] P4.5 Robust one-step VoI and small-horizon DP (`voi.py`, `dp.py`) — synthetic only
- [ ] P4.6 Matched-budget regret and severe-error rates on held-out dialogues

**Go/no-go:** go if strong nominal VoI / SAGE degrade noticeably under realistic channel misspecification (e.g. ≥ 10% higher decision cost when ρ_true is 0.2–0.3 below ρ_assumed) **and** a robust policy recovers a meaningful share of that loss *without* just asking more or abstaining more. If not, fall back to the conditional-answer angle (E8) or a short paper.

### Phase 3 — Methods
RC-2 (reliability-adjusted VoI) → RC-3 (DRO over K) → RC-4 (robust DP, horizon ≤ 3) → RC-5 (risk-constrained, calibrated). Prioritise robustness to the response model over heavy theory. Possible theory contributions: (i) a closed-form ask threshold under a ρ band, (ii) monotonicity / structure of the robust policy in ρ that permits more efficient calibration than generic LTT, (iii) a guarantee under bounded channel shift.

### Phase 4 — Experiments E1–E10
| ID | experiment |
|---|---|
| E1 | reproduce nominal VoI + SAGE-Agent |
| E2 | vary ask cost; cost–accuracy frontier |
| E3 | vary response reliability |
| E4 | misspecify intent prior |
| E5 | misspecify response channel (headline) |
| E6 | entropy reduction vs realised decision value |
| E7 | one-step vs multi-step |
| E8 | conditional answer vs clarify |
| E9 | risk-constrained calibration |
| E10 | held-out domains and *independently built* simulators (Ask2Decide-calibrated traces if released; otherwise a separate simulator family) |

### Baselines to beat
| method | what we must show |
|---|---|
| Dong et al. VoI (ACL 2026) | better decisions when response probabilities are misspecified |
| SAGE-Agent (ACL Findings 2026) | lower interaction cost at matched task performance |
| ClarifyAgent (ClarifyMT-Bench) | principled reliability handling beats prompted persona inference |
| CIGAsk (EMNLP Findings 2026) | consequence-sensitive decisions beat information-gain rewards |
| DialogGRPO (EMNLP 2026) | competitive multi-turn efficiency without post-training |
| Deng et al. (ICML 2026) | more robust to imperfect replies |
| CLAM | better risk–coverage trade-off |
| CAP / Learn then Test | advantage over ordinary abstention and calibration |
| strong prompting baseline | gain beyond prompting the LLM to consider costs |
| nominal POMDP / robust POMDP | gain attributable to robustness / to the NLP-specific construction |

### Datasets and environments
| dataset | use | scoring | status |
|---|---|---|---|
| ClarifyBench (A/E/I) | primary SAGE comparison | programmatic tool-call matching | in `external/` |
| AskBench (AskMind / AskOverconfidence) | QA clarification | LLM judge simulates the user and grades | code in `external/`, data via HF |
| OR-Clarify | executable optimisation outcomes | solver feasibility / objective (plus LLM judge for slot recovery) | HF, licence to confirm |
| CAmbigNQ | open-domain ambiguous QA (5,653) | reference answers | source to confirm |
| RegretBench | regret metric + cooperative / vague / contradictory personas (E10) | regret vs semantic reference | code on GitHub |
| Ask2Decide | human-calibrated operator (CalOp), exact regret labels | solver | no code or traces in v2 |
| VagueBench, ClarifyMT-Bench | open-domain elicitation; six heterogeneous personas | — | to check |
| clarification-enhanced τ-bench | executable tool-use outcomes | executable | to check |

Use ≥ 3 datasets and ≥ 4 backbones. Report synthetic channels as stress tests, not as validated models of human behaviour. Headline metric: end-to-end decision cost, not number of questions asked.

**Internal targets:** −10% total decision cost vs the strongest baseline; −20% severe failures; fewer questions at matched success; non-inferior under oracle users.

> Goals, success criteria, the staged experiment plan and the SOTA table live in `notes/research_plan.md`.

### Compute constraint (noted 2026-11-28)
LLM access is only through **Codex on Nige's machine** (no API key). The Codex usage limit, about 200 calls per window, is the binding constraint: the full ClarifyBench_A split needs about 10–15k calls. ClarifyBench runs resume from the on-disk cache after each reset, and non-LLM work (theory, sandbox ablations, pipelines, baselines, paper draft) proceeds in between.

## 2. Immediate next actions
1. ~~Novelty check~~ (done, `notes/novelty.md`). ~~Phase-1 sandbox + over-asking figure~~ (done).
2. Fix the robustness gap the sandbox exposed: implement RC-2 (online / empirical-Bayes estimate of ρ, μ) and a minimax-regret variant of `dp.py`, and re-run Figure 1 with both.
3. Run `uv run python -I scripts/fetch_data.py` locally and finish `notes/env_audit.md` (P4.1).
4. P4.2: a nominal VoI policy on ClarifyBench_A with one backbone, plus the channel wrapper around its LLM user simulator.
5. Read the five new papers listed in `notes/novelty.md`; RegretBench code is public (github.com/ngocminhta/RegretBench), but Ask2Decide v2 lists no code or traces.

## Writing and figures (all ACL-27 papers)
Follow [../STYLE.md](../STYLE.md):
- **Prose:** goes through the academic-humanizer pass (audit, rewrite, change log; numbers, cites and run IDs untouched).
- **Figures:** use the figures4papers house style through the vendored `figures/figstyle.py`. Process and component figures follow its *Miscellaneous* schematics: tinted components, block arrows, dashed side signals, lettered panels.
