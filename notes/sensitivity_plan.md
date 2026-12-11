# Sensitivity analysis plan (Codex r9 item 1)

Status: run 2026-12-07 (results in notes/draft_v1/appendix_sensitivity.md and Section 5.7). CPU only, no LLM calls, no API. Nothing here changes a result already in the paper.

## Question
Codex r9: the sign of "plug-in loses to never asking" depends on selected synthetic channels and on a continuation map fixed to the reference channel (0.8, 0). Which design choice sets the sign?

Working hypothesis: on the mistaken profiles the oracle has almost no headroom (gain 0.0006 to 0.0008) because the map mu is built for reliability 0.8 and no misleading replies, so after paying the 0.05 question cost most asks are worse than stopping. If so, the sign should flip when mu is matched to the true channel, and when the question cost falls. The random per-intent profile (asking wins) is consistent with this, since some intents there are close to the reference channel.

## Axes (all on ProductRecommendation, 176 two-question tasks, same adapter and loss)
1. Continuation reference channel for mu: (rho_ref, mislead_ref) in {(0.6, 0), (0.7, 0), (0.8, 0) [paper], (0.9, 0), (1.0, 0), matched to the true profile}. "Matched" builds mu from the profile's own (rho, mislead), for the two fixed profiles; for hetero_random use per-intent true rows. This is the key condition: it separates "replies are mistaken" from "the map assumes the wrong channel".
2. Question cost c in {0.02, 0.05 [paper], 0.10} (adapter `build(cost=...)`).
3. Deferral loss d in {0.15, 0.25 [paper], 0.40} (adapter `build(defer_loss=...)`), run only at the paper map and matched map, to limit cells.
4. Profiles: truthful, p70_20, p50_30, hetero_random (erasure_25 omitted; it behaves like truthful).
5. Sample size n in {10, 50} plus exact.

## Cell count and cap
- Axes 1 x 2 x 4 profiles x 3 sample settings = 6 x 3 x 4 x 3 = 216 cells, plus axis 3: 2 maps x 2 extra d x 3 c-fixed... kept to 2 x 2 x 4 x 3 = 48 cells. Total 264 cells.
- 4 draws per task, family bootstrap B = 800 (round-12 settings). No tuning of lambda or m: the penalty stays at 0.02, the TV ball at m/sqrt(n) with m 0.1 (n of 10) and 0.25 (n of 50), as frozen.
- Hard cap: abort if wall time exceeds 90 minutes on one CPU process; run per axis and log timings.

## Outputs per cell
Plug-in, penalty, oracle minus always-stop (paired, family bootstrap), harmful-ask rate, missed-ask rate, oracle ask rate, oracle gain over stop. One table: sign map of plug-in minus always-stop over (rho_ref, c) per profile at n of 10. Seeds: 7000 + cell index (new, documented in Appendix A.4).

## Decision rules fixed in advance
- If the sign flips (plug-in minus always-stop < 0 with an interval below zero) at matched mu or at c = 0.02, report that the paper's sign result is conditional on the mismatch between mu and the profile, and rewrite the Discussion and abstract around that boundary (this makes the contribution a map of when over-asking occurs).
- If it does not flip anywhere except hetero_random, report that the sign is robust to these choices on the tasks tested.
- Either outcome goes into a new Section 5.7 (about 150 words) and Appendix C; both stay exploratory, using families already seen.

## Replication on fresh records
Run only the paper map and the matched map, c = 0.05, n of 10 and 50, on the 3,407 OpenDomainQA records (reuse `precheck_round12.py` with a new mu argument; 2 draws). This is descriptive, as those records were used before.

## Script and checks
- New `scripts/sensitivity_mu_cost.py` reusing `cell` logic from `sweep_sample_size.py` with `mu` and cost/deferral as arguments. Unit check: at (0.8, 0), c = 0.05, d = 0.25 it must reproduce Table 1b numbers exactly (same seeds for that one cell).
- Verify the arguments reach the code (a past parsing lesson): print mu rows and costs for one task in each condition.

## What it cannot settle
Still one benchmark and one simulated channel family; no new forecaster family; matched mu uses knowledge a deployed system lacks, so it is a diagnostic like the oracle.
