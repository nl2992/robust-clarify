# Experiment Tracker
| Run ID | Milestone | Purpose | System / Variant | Split | Metrics | Priority | Status | Notes |
|---|---|---|---|---|---|---|---|---|
| R001 | M0 | fix | MixtureChannel per-user evaluation | sandbox | test | MUST | DONE (Stage A) | documented; A6 evaluated per user |
| R002 | M0 | fix | `band()` vertices on ρ+μ=1 | sandbox | test | MUST | DONE (Stage A) | |
| R003 | M0 | fix | `dp.py` robust recursion labelled heuristic | sandbox | docstring | MUST | DONE (Stage A) | see R014 |
| R004 | M0 | build | erasure-only Bayes-adaptive planner | sandbox | test | MUST | DONE (Stage A, `adaptive.py`) | μ=0 only |
| R013 | M0 | build | joint η inference with θ | sandbox | enumeration test | MUST | DONE (M1, `ravoi.py`) | round 2/3 review W2 |
| R015 | M0 | build | general-reader Beta mixture + EM prior fit | sandbox | enumeration test | MUST | DONE (M1, mixture + noisy-reader enumeration test; EM replaced by dev grid selection) | round 3 review R3-1 |
| R014 | M0 | clean | remove the robust-exactness paragraph from `dp.py` | — | — | MUST | DONE | W11 |
| R017 | M0 | clean | `notes/stage_a_results.md`: withdraw convexity; add A5 cost caveat | — | — | MUST | DONE | W11 |
| R016 | M1 | rerun | A5 under the uniform conditional burden | sandbox | cost | MUST | DONE (`notes/stage_m1_results.md`) | R3-6 |
| R018 | M1 | mechanism | adaptive vs update-off vs dev-fixed vs oracle × Var(s) | sandbox | cost gap | MUST | DONE: gain 0 → 4.0% as Var(s) grows | **gate** |
| R019 | M1 | mechanism | 2×2 {adaptive, fixed} × {conditional on, off} × μ∈{0,.1,.2} | sandbox | cost, conditional rate | MUST | DONE: complementary (4–5.5% on vs 1.8–3.1% off) | W6 |
| R020 | M1 | mechanism | switch diagnostic at matched post-NULL histories | sandbox | switch rate vs Corollary 1 | MUST | DONE: Corollary 1 agrees 300/300 | R3-8 |
| R021 | M1 | selection | λ and fixed comparator under the 2% cooperative constraint | sandbox dev | C_pop, C_coop | MUST | DONE: m0=.75, λ=2, κ=.1; coop +0.4% | R3-7 |
| R008 | M2 | baseline | ClarifyBench baseline, RA-VoI gate, cap1, persona; clean vs (s=0.5, η=0.1); nominal VoI / SAGE still TODO | ClarifyBench_A (20 short tasks, 18 headline) | coverage, Q/task, turns | MUST | PARTIAL (batch 2: decision cost c=1 noisy: RA-VoI 7.39 vs baseline 7.72, −4.3%; −10.5% on 1-follow-up tasks; quota hit at 78 calls, baseline only reached n=23): baseline Q/task +46% under channel; RA-VoI −32% vs baseline at equal coverage and = baseline on clean; 211 calls (`notes/clarifybench_pilot.md`) | reproduce one SAGE number still open |
| R009 | M3 | anchor | RA-VoI, update-off, dev-fixed, oracle, max–min | ClarifyBench_A | decision cost + CI | MUST | TODO | 1 backbone, 3 seeds |
| R022 | M3 | validity | conditional pilot under the execution contract | text-answer env (AskBench/OR-Clarify) | cost, judge-scored branch | MUST | TODO | needs local HF fetch |
| R010 | M4 | transfer | held-out persona family | ClarifyBench_A + RegretBench | decision cost | MUST | TODO | prior not refit |
| R011 | M4 | frontier | reader vs regex vs no-confusion | ClarifyBench_A | cost, reader accuracy | NICE | TODO | |
| R012 | M4 | breadth | +2 backbones | all | decision cost | NICE | TODO | |

| R023 | M1 | mechanism | confirmation/parity question so η is learnable | sandbox | cost, coop | MUST | DONE: T=4 gives −11.5% vs strongest feasible baseline, coop +1.7%; confirm questions −7.8% at exact depth 3 (`notes/stage_m1_results.md`) | closes the anchor gap (−4.9% → ≥10%?) |
| R024 | M1 | ablation | depth, prior strength/mean, η grid and true η, reader noise, horizon T, cooperative share | sandbox | test cost, coop | MUST | DONE: flat in T (−16.3% vs nominal at T=5); depth 2 = exact; η grid insensitive; η ≥ 0.2 not learnable in-dialogue even with confirmation questions (`notes/ablations.md`) | |
| R025 | M1 | mechanism | learn η from outcome feedback across sessions (returning users; θ revealed after execution) | sandbox, then ClarifyBench tool results | cost vs session index, coop | MUST | DONE (sandbox): −19.6% vs nominal from session 2, −26.6% by session 6, coop within 2% throughout; carrying η matters (s-only plateaus at 10.82) (`notes/sessions.md`) | ClarifyBench version next |
| R026 | M0 | theory | Lemma A, Corollary 1, NULL-streak count, one-step over-asking bound with numerical checks | sandbox | exact agreement | MUST | DONE: 4e-15, 300/300, 73/73 (`notes/theory.md`) | |
| R027 | M2 | baseline | ClarifyBench comparison agents: never-ask, cap-1, ClarifyAgent-style persona prompt (`src/rclarify/envs/baseline_agents.py`); `--agent {baseline,ravoi,persona,cap1,never}` | ClarifyBench_A | coverage, Q/task | MUST | CODE DONE, offline smoke test passes; LLM runs wait for Codex quota. Nominal VoI / SAGE EVPI need extra calls per step: deferred | |
| R028 | M3 | mechanism | η from execution feedback in the ClarifyBench gate (tool error right after an answer = evidence of a wrong answer); `--agent ravoi_eta` | ClarifyBench_A multi-request tasks | Q/task, coverage, decision cost | MUST | CODE DONE, tested offline; needs Codex runs | sandbox analogue: R025 |
| R029 | M2 | baseline | LLM-scored nominal VoI (Dong et al. style: ask iff (p_after − p_now)·L > c, one extra call per would-be question) and its RA-VoI version (× E[s]); `--agent voi` / `ravoi_voi` | ClarifyBench_A | Q/task, coverage, decision cost | MUST | CODE DONE, tested offline; needs Codex runs. SAGE EVPI is the same pattern with aspect candidates, folded into this comparison | |
| R030 | paper: experiments section (sandbox + ClarifyBench tables) and proofs appendix | done 2026-11-29 (paper/main.tex). refs.bib still missing: cite keys need real entries. |
| R031 | novelty N1/N2: question-dependent answerability (grouped u), Proposition 4 | done 2026-11-29. Single session: −6.2% on closed-only users, +4.8% on mixed TEST. P4 checks 200/200 (notes/answerability.md). |
| R031b | returning users, carry grouped u + η | done. Session 4: −4.0% vs carry shared s + η on TEST (8.50 vs 8.86), −9.4% on closed-only, +0.5% when groups do not differ. |
| R032 | ClarifyBench stress options: terse user (T2), LLM-written non-answers (E3), --tasks | code done, tests pass; needs Codex |
| R031c | answerability T = 4 ablation (single session) | done: grouped 10.59 vs shared 9.87 on TEST; grouped better on cooperative (4.38 vs 4.74). Claim stays cross-session. 6-session run in progress. |
| R033 | N4 question-price frontier in the sandbox: RA-VoI vs caps (notes/frontier.md) | done. Caps beat single-session RA-VoI on TEST at c ≤ 2 but cost 26–107% over the oracle on cooperative users; at c = 3 RA-VoI beats cap-1 on both. |
| R031d | answerability, 6 sessions | done. S6: −4.9% vs shared s on TEST (8.25 vs 8.68), −12.4% closed-only, +0.4% no-difference, −2.4% cooperative. Paper table updated. |
| R034 | OR-Clarify batch 3 (gpt-6-luna, n=10): shared planning step, open-hard client, ravoi_switch | done | Scaffold: RA-VoI 3.2 vs 6.3 questions under noise, cost 10.3 vs 13.4 (−23%); clean = baseline 8.4 (best). Cap-1 9.6 noisy / 9.1 clean. Open-hard: persona 10.3, RA-VoI 10.6, baseline 10.8. ravoi_switch never switched (agent ends first); forced follow-up fix pending. Paper sec:orclarify + fig_orclarify. |
| R035 | ClarifyBench gpt-6-luna, 7 agents + stress tests (28 paired tasks) | done. RA-VoI = baseline cooperative (9.93); noisy 10.29 vs 11.14 (−7.7%); cheaper than baseline in all 5 noisy settings (2–8%). Persona strongest on luna (9.00/9.93); cap-1 10.18. LLM-written non-answers: reader misses them, RA-VoI = baseline (10.89). ravoi_voi = voi. Paper tab:cb-luna. |
| R036 | OR-Clarify ravoi_switch with forced closed re-prompt + scaffold open-hard | done. Switch fires (1.6 vs 1.2 q) but hit rate 0.38 vs 0.50, cost 10.7 vs persona 10.3. Scaffold open-hard: RA-VoI 11.1 cheapest (persona 11.8, baseline 12.1). |
