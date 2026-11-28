# Stage A results (synthetic sandbox)

Run: `python -I scripts/run_stage_a.py` and `python -I scripts/fig_overasking.py` (CPU, ~20 s). Raw numbers are in `experiments/stage_a/*.csv` and `experiments/figures/fig1_overasking.csv`. The figure is `experiments/stage_a/stage_a.png`. 25 tests pass.

**Setting.** 8 intents with prior 0.5 on the top intent, 3 yes/no questions at cost 2, wrong answer 20 (60 if the true intent is the high-stakes one), abstain 15, horizon 3. The nominal planner assumes ρ = 0.9 (P of a truthful reply) and μ = 0 (P of a misleading reply). "Oracle" means the Bayes-optimal planner that knows the true channel. These are stress tests of the mechanism, not claims about real users.

## Headline numbers

| exp | question | result |
|---|---|---|
| A1 / Fig. 1 | does nominal VoI over-ask when ρ is overestimated? | **Yes.** At ρ = 0.2 it asks 2.8 questions and costs 16.06 vs 12.86 for the oracle (**+25%**), which is worse than never asking whenever ρ < 0.4. With misleading replies (ρ = 0.7, μ = 0.1): 14.27 vs 12.41 (**+15%**), with severe failures 2.0% vs 0.9%. At μ = 0.2: +39%. |
| A1 | does plain max-min robustness fix it? | **No.** Any band reaching ρ = 0.2, or μ = 0.3, collapses to never-ask (12.86 at every ρ). A narrow band [0.5, 0.9] helps a little at low ρ but costs +10% at ρ = 0.9. |
| A2a | RC-2 across users: plug-in (ρ, μ) from *labelled* calibration replies | **Closes the gap fast.** With 50 replies the gap to the oracle is ≤ 2.1% in all 5 settings, vs a nominal gap of up to 48%. *Caveat:* this needs replies labelled truthful vs misleading. From unlabelled replies only the answer rate s = ρ + μ is identifiable. |
| A2b | RC-2 within one dialogue: Bayes-adaptive planner, Beta prior on ρ (μ = 0) | It caps the worst case (14.8 vs 18.1 at ρ = 0.05) but pays about 0.3–0.4 at high ρ. Three turns are too few to learn ρ well inside one dialogue. |
| **A6** | **mixed population** (60% users ρ = 0.9, 40% ρ = 0.15): does per-user adaptation beat an *equally informed* fixed channel? | **Yes.** Bayes-adaptive with the population prior: **10.53**. Population-mean plug-in (ρ = 0.6): 11.64. Nominal: 11.24. Never-ask: 12.86. Per-user oracle: 9.71. The adaptive planner is 9.5% better than the equally informed fixed channel and recovers **46%** of the nominal-to-oracle gap. |
| A3 | minimax regret over a family of plug-in planners (grid of ρ ∈ 0.1…1, μ ∈ {0, .1, .2}) | It selects plug-in(ρ = 0.7, μ = 0.1) with max regret **6.26** vs 6.86 for never-ask / max-min and 9.47 for nominal. That's a 34% lower worst-case regret than nominal, but **only 9% better than never-ask**. The worst case is set by very unreliable users, so minimax regret is nearly as conservative as max-min (consistent with the ARIS reviewer's critique). |
| A4 | does the one-step closed-form ask threshold ρ* = c / (p_err L) match the DP? | **Exactly** (within the 0.001 grid) on 5 settings. The over-asking excess below ρ* equals c − ρ p_err L, matching the DP to machine precision. Over horizon 3 the excess grows with the overestimate ρ̂ − ρ (Fig. A4); it is not convex everywhere, so no convexity claim is made. |
| A5 | conditional answer vs ask *(original cost model: a wrong fallback paid no burden; superseded by `notes/stage_m1_results.md`)* | Allowing 2- or 3-way conditional answers cuts the oracle's cost by **28–63%**. As μ grows the first action switches from asking to a conditional answer (from μ ≥ 0.2, or μ ≥ 0.1 when cond_cost ≥ 5). Conditional answering is the natural fallback when replies are untrustworthy. |

## What this means for the go/no-go gate (`notes/research_plan.md` §3a)
1. *Degradation is real*: **met** in the sandbox (+25% / +15% / +39%). It still needs ≥ 2 real benchmarks.
2. *Robust policy recovers ≥ 50% of the gap without trivialising*: **not met by max-min or minimax regret.** The per-user Bayes-adaptive planner recovers **46%** on the mixed population and keeps asking reliable users (cost 7.88 vs oracle 7.61). That's close to the bar and points to the method: **adapt to each user's answer rate, with conditional answers as the safe fallback**, instead of choosing one robust policy for everyone.
3. *Non-inferior under ideal users*: the adaptive planner costs +3.5% on reliable users (7.88 vs 7.61), just above the 2% bar. A tighter prior or a population calibration (A2a) should close this.

## Bugs found and fixed in this round
- **Conditional answers depended on the belief** (top-k by b). That made the action set belief-dependent, so the "optimal" DP lost to a mismatched planner (10.66 vs 10.36). Now all (cover set, fallback) pairs are enumerated, with a regression test. *The earlier Figure-1 numbers (+22% / +31%) came from the buggy version and are superseded.*
- `band()` missed the vertices on ρ + μ = 1 (reported by the ARIS reviewer). Fixed and tested.
- `MixtureChannel` mixes per *turn*, not per *user*. This is now documented; per-user populations are evaluated component by component (A6).
- `dp.py`'s θ-rectangular robust recursion is a conservative heuristic, not the exact robust optimum (reviewer counterexample 5.86 vs 6.5). The docstring now says so.
- Integer ask costs crashed evaluation. Fixed and tested.

## Next (Stage A → B)
- RA-VoI as the ARIS proposal frames it: learn the answer rate s per user from non-answers, put a small grid on the error rate η given an answer, and infer them jointly with intent. A6 is the first version of this, and extending it to μ > 0 is next.
- Add a fixed, fully specified noisy-channel baseline at the population (s, η), as the ARIS reviewer requires.
- Then the B2 channel wrapper on ClarifyBench.
