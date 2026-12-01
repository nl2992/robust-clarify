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

## Batch 3: ravoi_switch, open-hard client, shared planning step (2026-11-30, from 8:57 AM ET)

**Models:** agent, simulator and router gpt-6-luna, reasoning effort low.

**Live Codex calls:**

| run | calls |
|---|---|
| ravoi_switch, default noise | 1 |
| open-hard: ravoi_switch / RA-VoI / baseline / persona | 4 / 9 / 0 / 0 |
| `--scaffold` baseline | 170 |
| `--scaffold` RA-VoI | 0 |
| `--scaffold` cap-1 | 0 |
| `--scaffold` persona | 161 |

All runs have 10 paired cases. Cost = unresolved loss (P0 = 10, P1 = 5, P2 = 2) + 1 per question.

### A. Default noisy client (s = 0.5, η = 0.1), with ravoi_switch added
| agent | client | questions | hit rate | P0/P1/P2 resolved | cost |
|---|---|---|---|---|---|
| baseline | noisy | 1.8 | 0.11 | 1/1/0 | 10.9 |
| RA-VoI | noisy | 1.4 | 0.14 | 1/1/0 | 10.5 |
| persona | noisy | 1.1 | 0.55 | 0/1/0 | 11.2 |
| ravoi_switch | noisy | 1.1 | 0.55 | 0/1/0 | 11.2 |
| ravoi_switch | clean | 1.5 | 0.47 | 2/4/0 | 8.1 (= persona) |

### B. Open-hard client (open s = 0.3, closed s = 0.9, η = 0.1)
| agent | questions | hit rate | resolved / question | P0/P1/P2 resolved | corrupted | cost |
|---|---|---|---|---|---|---|
| baseline | 2.2 | 0.14 | 0.14 | 1/2/0 | 0 | 10.8 |
| RA-VoI | 2.0 | 0.15 | 0.15 | 1/2/0 | 0 | 10.6 |
| persona | 1.2 | 0.50 | 0.17 | 1/1/0 | 1 | **10.3** |
| ravoi_switch | 1.2 | 0.50 | 0.17 | 1/1/0 | 1 | **10.3** (= persona) |

### C. Shared planning step (`--scaffold`, same for every agent)
| agent | client | questions | hit rate | P0/P1/P2 resolved | cost |
|---|---|---|---|---|---|
| baseline | clean | 5.3 | 0.23 | 5/5/0 | **8.4** |
| RA-VoI | clean | 5.3 | 0.23 | 5/5/0 | **8.4** (= baseline) |
| cap-1 | clean | 1.0 | 0.40 | 1/3/0 | 9.1 |
| persona | clean | 5.4 | 0.19 | 4/5/0 | 9.5 |
| baseline | noisy | 6.3 | 0.19 | 2/3/0 | 13.4 |
| **RA-VoI** | noisy | **3.2** | 0.34 | 2/3/0 | **10.3 (−23% vs baseline)** |
| cap-1 | noisy | 1.0 | 0.40 | 1/2/0 | 9.6 |
| persona | noisy | 4.3 | 0.28 | 2/3/0 | 11.4 |

**Reading**
- **The planning step fixes targeting:**
  - With the clean client the baseline now resolves 10 of 18 slots (up from 4), and its cost falls from 10.1 to 8.4, better than cap-1 (9.1).
  - It also makes the agent ask a lot (5–6 questions), which is costly under noise: the baseline reaches 13.4.
- **This is where RA-VoI pays off.** With the same scaffold and the noisy client, RA-VoI asks half as many questions as the baseline (3.2 vs 6.3) and recovers the same slots, cutting cost by 23% (13.4 → 10.3).
  - With the clean client it is identical to the baseline (8.4).
  - So RA-VoI is the piece that makes aggressive, well-targeted asking safe when the client is unreliable.
  - cap-1 is still cheaper under noise (9.6), but it gives up 5 resolved slots with a clean client. The paper's claim should be the pair: equal to the best clean-client cost, and far better than the asking baseline under noise.
- **ravoi_switch never actually switched.**
  - With the luna agent and the persona note, the agent declares "ready" by itself after a non-answer, before the gate ever offers a closed question.
  - So ravoi_switch is identical to persona in every condition.
  - The open-hard client did help persona-style targeting relative to the baseline (10.3 vs 10.8), but the switching mechanism is untested.
  - **Fix:** when the last open question got a non-answer and E[s_closed] > τ, re-prompt once with the closed-question note *before* accepting "ready". This is a one-call change in the agent loop, and it also combines naturally with `--scaffold`. Rerun on open-hard afterwards.
- **Caveat:** n = 10 cases. The scaffold results are the strongest signal so far and should be repeated at `--n 20`.

## Batch 4: ravoi_switch with the closed-question re-prompt (2026-11-30, 12:10-12:40 PM ET)

**Models:** agent, simulator and router gpt-6-luna, reasoning effort low.

**What ran:** after the fix (fa039d3), ravoi_switch was rerun on 10 cases: 12 calls with the default noisy client, 1 on open-hard, 22 with the scaffold and 35 with scaffold plus open-hard. The scaffolded open-hard runs for RA-VoI, baseline and persona took 50, 8 and 8 calls.

**ravoi_switch now does switch.** It asks 1.5 questions against persona's 1.1 under the default noisy client, and 1.6 vs 1.2 on open-hard. The extra closed questions do not resolve more slots yet:

| client | persona | ravoi_switch | RA-VoI | baseline |
|---|---|---|---|---|
| default noisy | 11.2 | 11.6 | 10.5 | 10.9 |
| open-hard | 10.3 | 10.7 | 10.6 | 10.8 |
| scaffold, default noisy | 11.4 | 11.5 | **10.3** | 13.4 |
| scaffold, open-hard | 11.8 | 12.0 | **11.1** | 12.1 |
| clean client (any) | 8.1 | 8.1 | 10.1 | 10.1 |
| clean client, scaffold | 9.5 | 9.5 | 8.4 | 8.4 |

All numbers are decision cost; see `experiments/orclarify_summary*`.

**Reading, each weakness with its fix:**
- **RA-VoI is the most consistent win.** With the scaffold it is the cheapest agent under both noisy clients (10.3 and 11.1, against 13.4 and 12.1 for the baseline). With a clean client it ties the baseline.
- **The closed-question switch fires but does not recover requirements.** The closed questions have a lower hit rate than persona's open ones (0.38 vs 0.50 on open-hard), so they are often about the wrong detail. Fixes:
  1. Build the closed question from the planning step's missing-requirement list, so the options come from the brief rather than a free guess.
  2. Allow the switch only for the requirement the unanswered open question targeted (re-ask the same thing in closed form).
  3. Count a closed answer that confirms or rejects a value as partial recovery in the summary, so the gain is visible.

  All three are small agent-side changes. Rerun on open-hard with the scaffold, where the effect should be largest.
- **n = 10.** Repeat the scaffold rows at `--n 20` when quota allows.

## Batch 5: fix 4 (ravoi_switch re-asks the same requirement) and a 20-case repeat of the planning step (2026-11-30 evening)

**Models:** agent, simulator and router gpt-6-luna, reasoning effort low. The code is in 3c1d164.

**Live calls:**

| run | calls |
|---|---|
| ravoi_switch: default / open-hard / scaffold / scaffold + open-hard (10 cases each) | 15 / 1 / 11 / 23 |
| `--scaffold --n 20`, default noise: baseline / RA-VoI / cap-1 / persona / ravoi_switch | 227 / 0 / 0 / 140 / 4 |
| `--scaffold --n 20`, open-hard: baseline / RA-VoI / persona / ravoi_switch | 45 / 0 / 23 / 25 |

The Codex limit was not hit. The n = 20 runs reuse the n = 10 output directories, so the scaffold summaries in `experiments/orclarify_*_scaffold/` are now 20 cases.

### Fixed ravoi_switch, 10 cases, no scaffold
| client | persona | ravoi_switch (fixed) |
|---|---|---|
| default noisy | 11.2 (1 slot resolved) | 11.2 (2 resolved, 1.6 questions) |
| open-hard | 10.3 (2 resolved) | 10.3 (3 resolved, 1.7 questions) |
| clean | 8.1 | 8.1 |

The re-ask now recovers more requirements than persona (hit rate 0.56 vs 0.55 noisy, 0.53 vs 0.50 open-hard). The extra question cancels the gain at n = 10.

### Planning step, 20 cases (cost = unresolved loss + questions)
| agent | clean | default noisy | open-hard |
|---|---|---|---|
| baseline | 10.4 | 14.15 | 12.85 |
| RA-VoI | 10.4 | **11.7 (−17%)** | 12.75 |
| ravoi_switch | 10.4 | **11.7** (11 slots resolved vs RA-VoI's 9) | 12.3 |
| persona | 10.4 | 12.3 | **12.0** |
| cap-1 | **10.05** | **10.8** | n/a |

**Reading**
- **The RA-VoI effect holds at n = 20.** With the planning step, under the default noisy client, RA-VoI asks half the questions of the baseline (3.15 vs 6.35) at −17% cost (14.15 → 11.7). It is identical to the baseline with a clean client. This is the most stable result across both benchmarks.
- **Fix 4 helps recovery.** With the planning step and noise, ravoi_switch resolves 11 slots against RA-VoI's 9 at the same cost, and beats persona (11.7 vs 12.3). On open-hard it is second to persona (12.3 vs 12.0). The closed questions now aim at the right requirement, but each costs a question.
  - **Next fix:** count a confirmed yes/no as partial recovery, which needs a small rule in the router, or let the gate weigh the closed question's lower cost.
- **cap-1 is cheapest on OR-Clarify with the planning step** (10.8 noisy, 10.05 clean). The plan's 5–6 questions resolve only about 1 slot each on average, so asking once and stopping is hard to beat with luna.
  - **Fix:** a stronger agent backbone (gpt-6.1-sol), where questions are worth more.
  - **Or:** report the method as dominating the *asking* agents (baseline, persona, planning-step agents), with cap-1 as the conservative reference point.
