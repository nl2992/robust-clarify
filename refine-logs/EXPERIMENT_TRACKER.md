# Experiment Tracker
| Run ID | Milestone | Purpose | System / Variant | Split | Metrics | Priority | Status | Notes |
|---|---|---|---|---|---|---|---|---|
| R001 | M0 | fix | MixtureChannel per-user evaluation | sandbox | test | MUST | DONE (Stage A) | documented; A6 evaluated per user |
| R002 | M0 | fix | `band()` vertices on ρ+μ=1 | sandbox | test | MUST | DONE (Stage A) | |
| R003 | M0 | fix | `dp.py` robust recursion labelled heuristic | sandbox | docstring | MUST | DONE (Stage A) | see R014 |
| R004 | M0 | build | erasure-only Bayes-adaptive planner | sandbox | test | MUST | DONE (Stage A, `adaptive.py`) | μ=0 only |
| R013 | M0 | build | joint η inference with θ | sandbox | enumeration test | MUST | TODO | round 2/3 review W2 |
| R015 | M0 | build | general-reader Beta mixture + EM prior fit | sandbox | enumeration test | MUST | TODO | round 3 review R3-1 |
| R014 | M0 | clean | remove the robust-exactness paragraph from `dp.py` | — | — | MUST | TODO | W11 |
| R017 | M0 | clean | `notes/stage_a_results.md`: withdraw convexity; add A5 cost caveat | — | — | MUST | TODO | W11 |
| R016 | M1 | rerun | A5 under the uniform conditional burden | sandbox | cost | MUST | TODO | R3-6 |
| R018 | M1 | mechanism | adaptive vs update-off vs dev-fixed vs oracle × Var(s) | sandbox | cost gap | MUST | TODO | **gate** |
| R019 | M1 | mechanism | 2×2 {adaptive, fixed} × {conditional on, off} × μ∈{0,.1,.2} | sandbox | cost, conditional rate | MUST | TODO | W6 |
| R020 | M1 | mechanism | switch diagnostic at matched post-NULL histories | sandbox | switch rate vs Corollary 1 | MUST | TODO | R3-8 |
| R021 | M1 | selection | λ and fixed comparator under the 2% cooperative constraint | sandbox dev | C_pop, C_coop | MUST | TODO | R3-7 |
| R008 | M2 | baseline | never-ask, nominal VoI, SAGE, ClarifyAgent | ClarifyBench_A | success, cost, Q/task | MUST | TODO | reproduce one SAGE number |
| R009 | M3 | anchor | RA-VoI, update-off, dev-fixed, oracle, max–min | ClarifyBench_A | decision cost + CI | MUST | TODO | 1 backbone, 3 seeds |
| R022 | M3 | validity | conditional pilot under the execution contract | text-answer env (AskBench/OR-Clarify) | cost, judge-scored branch | MUST | TODO | needs local HF fetch |
| R010 | M4 | transfer | held-out persona family | ClarifyBench_A + RegretBench | decision cost | MUST | TODO | prior not refit |
| R011 | M4 | frontier | reader vs regex vs no-confusion | ClarifyBench_A | cost, reader accuracy | NICE | TODO | |
| R012 | M4 | breadth | +2 backbones | all | decision cost | NICE | TODO | |
