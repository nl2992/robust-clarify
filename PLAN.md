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
| `voi.py` | one-step VoI with an imperfect channel (informative / uninformative / misleading replies); robust one-step VoI over a ρ band | **started** (tested against the memo's toy example: answer 6.0 vs ask 3.2) |
| `channels.py` | controlled user simulators: oracle, helpful, partial, vague, mistaken, impatient, heterogeneous | todo |
| `beliefs.py` | intent beliefs from an LLM (sample candidate interpretations, then cluster and normalise), with temperature / ensemble variants | todo |
| `policies/` | RC-1 nominal VoI (Dong et al.), SAGE-style EVPI, entropy / info-gain, CLAM, a prompting baseline, RC-2..RC-5 | todo |
| `dp.py` | finite-horizon belief DP over small discrete intent sets, nominal and robust (rectangular sets), horizon ≤ 3 | todo |
| `calibrate.py` | Hoeffding + union bound over a policy family, then Learn-then-Test; severe-error constraint P(H_π) ≤ ε | todo |
| `envs/` | adapters: ClarifyBench (`external/ClarifyBench`), AskBench (`external/askbench`), OR-Clarify, CAmbigNQ | todo |
| `metrics.py` | total decision cost, severe-failure rate, questions per task, task success, regret vs oracle-intent policy | todo |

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

Use ≥ 3 datasets and ≥ 4 backbones. Report synthetic channels as stress tests, not as validated models of human behaviour. Headline metric: end-to-end decision cost, not number of questions asked.

**Internal targets:** −10% total decision cost vs the strongest baseline; −20% severe failures; fewer questions at matched success; non-inferior under oracle users.

## 2. Immediate next actions
1. `uv sync` and run `uv run pytest`.
2. Read Dong et al. §3 (how b and K are estimated) and the SAGE-Agent method section; write down in `notes/literature.md` exactly where each one assumes a helpful user.
3. Build the Phase-1 sandbox (`channels.py`, `dp.py`) and produce the over-asking figure.
4. Check whether Ask2Decide and RegretBench have released their traces or code.
