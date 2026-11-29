# OR-Clarify pilot

**Status (2026-11-29): not run yet.** The Codex usage limit, hit during ClarifyBench batch 4, locks Codex until **Dec 4th, 2026, 2:11 PM local**. No OR-Clarify calls have been made.

Ready to run once the limit lifts (setup and call estimates are in `notes/env_audit.md`):
1. Router check on the dataset's reference questions (about 30 gpt-6-luna calls):
   `uv run python scripts/check_orclarify_router.py --k 30 --max-calls 40`
   This writes `experiments/orclarify_router_check.json` (recall, and false hits on multi-slot cases).
2. Pilot, 10 cases, both conditions:
   `uv run python scripts/run_orclarify_pilot.py --n 10 --max-calls 250 --agent {baseline,ravoi,cap1,persona}`
   This writes `experiments/orclarify_<agent>/summary.json` and `per_case.csv` with questions, asked / resolved / corrupted slots, severity-weighted unresolved loss (P0 = 10, P1 = 5, P2 = 2) and decision cost.

This note will get the per-agent table (questions, resolved slots by severity, decision cost) after the run.

## Router check, partial (2026-11-29, 17:50 UTC)
`scripts/check_orclarify_router.py --k 30` stopped at the Codex usage limit after 12 live calls; the limit message says to retry at **5:48 PM local**. 11 of the 30 sampled slots were checked: each slot's first reference question was routed with gpt-6-luna.
- **Recall:** 11 / 11. The target slot was hit every time.
- **False hits:** 0 / 9 on multi-slot cases. No other slot of the same case was hit.

These are encouraging but small numbers. The remaining 19 run from the cache plus about 19 calls when the limit lifts. Results are in `experiments/orclarify_router_check.json`.
