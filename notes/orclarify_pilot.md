# OR-Clarify pilot

**Status:** first pilot run on 2026-11-29 (see the gpt-6-luna section below). Original status line: The Codex usage limit, hit during ClarifyBench batch 4, locks Codex until **Dec 4th, 2026, 2:11 PM local**. No OR-Clarify calls have been made.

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

## Pilot 1: gpt-6-luna, 10 cases (2026-11-29, 10:54-11:20 PM ET)

**Models:** agent gpt-6-luna; simulator and router gpt-6-luna; reasoning effort low (via `codex exec`). Results are in `experiments/orclarify_*_gpt-6-luna/`, and the table is in `experiments/orclarify_summary_gpt-6-luna/`.

**What ran:**
- **baseline:** 10 cases, 71 live calls.
- **ravoi and cap1:** 10 cases, **0 live calls**, because every prompt was already cached from the baseline (the gate and the cap only cut dialogues short).
- **persona:** stopped at the Codex usage limit after 16 calls with 1 case, so it is left out of the paired table.

The limit message says to retry at **Nov 30th, 2026, 3:52 AM** local.

**Paired table (10 cases, 18 hidden slots: 6 P0, 8 P1, 4 P2).** Decision cost = unresolved loss (P0 = 10, P1 = 5, P2 = 2) + 1 per question.

| agent | client | questions | P0 resolved | P1 resolved | P2 resolved | corrupted | unresolved loss | **decision cost** |
|---|---|---|---|---|---|---|---|---|
| baseline | clean | 2.0 | 1/6 | 3/8 | 0/4 | 0 | 8.1 | 10.1 |
| baseline | noisy (s=.5, η=.1) | 1.8 | 1/6 | 1/8 | 0/4 | 0 | 9.1 | **10.9** |
| RA-VoI | clean | 2.0 | 1/6 | 3/8 | 0/4 | 0 | 8.1 | 10.1 (= baseline) |
| RA-VoI | noisy | 1.4 | 1/6 | 1/8 | 0/4 | 0 | 9.1 | **10.5 (−3.7%)** |
| cap-1 | clean | 0.7 | 1/6 | 1/8 | 0/4 | 0 | 9.1 | 9.8 |
| cap-1 | noisy | 0.7 | 1/6 | 1/8 | 0/4 | 0 | 9.1 | 9.8 |

**Reading**
- **RA-VoI behaves as designed.** With the noisy client it asks 22% fewer questions (1.4 vs 1.8) and recovers the same slots. With the clean client it is identical to the baseline.
- **The main bottleneck is question targeting, not the reply channel.**
  - With the clean client, 12 of the baseline's 20 questions hit no hidden slot. They ask about things already in the brief or not withheld, and get the fact-bounded "nothing to add" reply.
  - So only 4 of 18 slots are resolved even with a perfect client. Asking is worth little here, which is why cap-1 is cheapest.
- **Fixes, in order of cost:**
  1. Rerun the agent on gpt-6.1-sol when quota allows. A stronger model should ask about the withheld requirements more often (luna was used only to save quota).
  2. Give every agent the same short "list the missing requirements first" step before asking. This is shared scaffolding, not part of RA-VoI, so the comparison stays fair.
  3. Report slot recall per question next to cost, so targeting and robustness are measured separately.
- **Router:** earlier it scored 11/11 on reference questions. The no-slot replies here look correct on inspection: for example, "Is the 50-worker training target cumulative...?" asks about a visible fact. A wider check is still pending (19 more router calls).

**Targeting metrics** (added to `scripts/orclarify_summary.py`): question hit rate is the share of questions that hit a withheld requirement; resolved per question is slots resolved ÷ questions.

| agent | client | hit rate | resolved / question |
|---|---|---|---|
| baseline | clean | 0.40 | 0.20 |
| baseline | noisy | 0.11 | 0.11 |
| RA-VoI | clean | 0.40 | 0.20 |
| RA-VoI | noisy | 0.14 | 0.14 |
| cap-1 | both | 0.29 | 0.29 |

**Fix 2 implemented:** `--scaffold` adds one shared planning call before the dialogue ("list the requirements missing from the brief", up to 6 items), and its list goes into every agent prompt. The step is identical for baseline, RA-VoI, cap-1 and persona. Scaffolded runs go to `experiments/orclarify_<agent>[_<model>]_scaffold/`. Without the flag the prompts are byte-identical to before, so cached calls stay valid.

## Pilot 1 completed: persona added (2026-11-30, 3:56-4:02 AM ET)

**Models:** agent, simulator and router gpt-6-luna, reasoning effort low.

**What ran:**
- **persona:** finished its 10 cases with 31 live calls.
- **baseline, RA-VoI, cap-1:** reran from cache with 0 calls.
- **`--scaffold` baseline:** started, then hit the **Codex usage limit after 49 calls** with 1 case. The retry is **8:54 AM** local. That partial run is not reported.

**All four agents, 10 paired cases (18 slots: 6 P0, 8 P1, 4 P2).** Cost = unresolved loss (P0 = 10, P1 = 5, P2 = 2) + 1 per question.

| agent | client | questions | hit rate | resolved / question | P0 / P1 / P2 resolved | corrupted | **decision cost** |
|---|---|---|---|---|---|---|---|
| baseline | clean | 2.0 | 0.40 | 0.20 | 1 / 3 / 0 | 0 | 10.1 |
| baseline | noisy | 1.8 | 0.11 | 0.11 | 1 / 1 / 0 | 0 | 10.9 |
| RA-VoI | clean | 2.0 | 0.40 | 0.20 | 1 / 3 / 0 | 0 | 10.1 |
| RA-VoI | noisy | 1.4 | 0.14 | 0.14 | 1 / 1 / 0 | 0 | 10.5 |
| cap-1 | clean | 0.7 | 0.29 | 0.29 | 1 / 1 / 0 | 0 | 9.8 |
| cap-1 | noisy | 0.7 | 0.29 | 0.29 | 1 / 1 / 0 | 0 | 9.8 |
| persona | clean | 1.5 | 0.47 | 0.40 | 2 / 4 / 0 | 0 | **8.1** |
| persona | noisy | 1.1 | 0.55 | 0.09 | 0 / 1 / 0 | 0 | 11.2 |

**Reading**
- **Persona is best with the clean client** (cost 8.1). Its prompt makes the agent think about the client before asking, and that improves targeting: hit rate 0.47, and the most slots resolved (6 of 18).
- **Under noise, persona targets well (0.55) but resolves little** (0.09 per question). Its questions often met non-answers, and it never re-asked.
- **RA-VoI** still saves questions under noise at equal recovery, matching the earlier result.
- **These two point to a combination worth testing:** persona-style targeting plus the RA-VoI gate. That is a prompt change on top of the same gate, with no new module. Run it as `ravoi + persona note` (a small agent kind) next to the `--scaffold` runs, which test the same targeting idea in a method-neutral form.
- **n = 10 is small.** The ranking between baseline, RA-VoI and cap-1 under noise moves by about one question per case, so the next step is `--n 20` once quota allows.
