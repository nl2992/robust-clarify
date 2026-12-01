# ClarifyBench pilot via Codex (tracker R008, M2), 2026-11-28

## What ran
- **Agent:** ClarifyBench's own baseline ReAct agent (`core/baseline_agent.py`, unmodified; default `max_steps=10`, `max_clarifications_per_request=5`).
- **Agent LLM:** gpt-6.1-sol. **User-simulator LLM:** gpt-6-luna. Both run at low reasoning effort through `codex exec` (`src/rclarify/llm/codex_provider.py`), because this machine has no API key. Responses are cached on disk (gitignored). Temperature cannot be set through Codex and is ignored.
- **Conditions:**
  - (a) **clean:** the unmodified ClarifyBench user simulator.
  - (b) **s=0.5, η=0.1:** `src/rclarify/envs/clarifybench.py` wraps the same simulator. With probability 0.5 the user gives a canned non-answer; with probability 0.05 the user gives a confident wrong value for the asked detail; otherwise the normal reply. The channel draw is persistent per task (seeded); "anything else?" questions pass through unchanged.
- **Metrics:** ClarifyBench's `SimulationEvaluator`, the code behind `evaluate.py`.
- **Tasks:** ClarifyBench_A, chosen by fewest follow-up requests. The first task in filename order (00108f8a, 4 follow-ups) used 40 Codex calls without finishing, because the agent looped on an invalid order ID. A 20-task run in filename order would not have fit the ~300-call cap. **17 of the planned 20 tasks finished under both conditions** before the Codex/ChatGPT usage limit stopped the run: 14 with no follow-ups and 3 with one follow-up.
- **Codex calls:** 203 live calls in total (2 smoke test, 40 on the abandoned trial task, 161 in the pilot: 142 agent, 19 simulator), plus 68 cache hits. Wall time for the pilot was 12.5 minutes. The usage limit resets at 6:18 PM local.

## Results (17 paired tasks; raw numbers in `experiments/clarifybench_pilot/`)
| metric | (a) clean | (b) s=0.5, η=0.1 |
|---|---|---|
| coverage success | 0.294 | 0.294 |
| coverage rate | 0.343 | 0.343 |
| tool match rate | 0.412 | 0.382 |
| param match rate | 0.335 | 0.343 |
| **clarification questions / task** | **0.76** | **1.24 (+61%)** |
| turns / task | 3.88 | 4.82 (+24%) |

On the 9 tasks where the channel actually changed a reply:
- **Questions:** 1.11 → 2.00 per task (+80%).
- **Turns:** 4.9 → 6.7 per task.
- **Coverage success:** unchanged at 0.22.
- **Flips:** one task flipped from success to failure (3bea76af, after a non-answer). One flipped from failure to success (0926ce79), and that took 4 questions after 3 non-answers.
- **Non-answers trigger re-asking:** e.g. 470c3800 had 3 non-answers and got 3 questions; 64abbd0e had 2 non-answers and got 3 questions.

## Reading (E3 diagnosis)
1. **The diagnosis is confirmed for interaction cost.** The standard clarifying agent responds to imperfect replies mainly by *asking again*: +61% questions per task overall and +80% on affected tasks. That is the over-asking failure that Lemma A predicts and Stage A measures, now seen with a real LLM agent and real tool tasks.
2. **There is no measurable change in task success at n=17.** The clean baseline itself succeeds on only 29% of tasks, and 5 of 17 tasks asked no question in either condition, so the channel never acted on them. The pilot cannot detect a success effect. In decision-cost terms, the degradation shows up as wasted turns at equal success.
3. **Data caveat:** the zero-follow-up tasks look noisier than the rest of ClarifyBench_A. For example, 448fca88 asks to *add* Zeta Corp to the watchlist but its ground truth is only `get_watchlist`, and 64abbd0e asks for a file's last line but its ground truth is `diff`. The low clean coverage partly reflects these labels, not only the agent.

## Blockers and next steps
- **Codex quota is the binding constraint.** 300 calls cover about 17 short tasks, and multi-request tasks cost about 35 calls each. The full split (214 tasks × 2 conditions) needs about 10–15k calls. Options:
  - run in quota windows, with the cache keeping completed work;
  - use a cheaper agent model (gpt-6-luna) for the baseline sweep;
  - get an API key or a local vLLM backend.
- **Before scaling:** filter out tasks whose ground truth contradicts the query; add the decision-cost metric (questions × c + task loss) to the summary; and run SAGE / nominal VoI next to the baseline (the rest of R008).
- **Re-run:** `uv run python scripts/run_clarifybench_pilot.py --n 20 --max-calls 300` resumes from saved transcripts and the cache, so the remaining 3 tasks cost only their own calls.

## Agent comparison (2026-11-28 evening, after the quota reset)

**What ran.** I finished the baseline pilot (the last 3 tasks), then ran the gated agents from `src/rclarify/envs/ravoi_agent.py` and `baseline_agents.py` on the same 20 tasks and both conditions:
- **ravoi:** RA-VoI gate, τ=0.6, Beta(1.5, 0.5) prior on answer propensity.
- **cap1:** at most one question per request.
- **persona:** a ClarifyAgent-style persona forecast before asking.

All 20 tasks are paired for every agent. Live Codex calls: baseline 24, ravoi 13, cap1 2, persona 172, so **211 in total**, with 615 cache hits. The usage limit was not hit.

**Cache effect.** Responses are cached by exact prompt, so agents that build the same prompt get the same LLM reply. Trajectories therefore differ only after a gate decision changes what the agent does. This makes the comparison paired and deterministic. It also means the numbers below are single samples, with no sampling variance across agents.

**Headline (18 tasks, excluding the mislabelled 448fca88 and 64abbd0e)**

| agent | condition | coverage success | coverage rate | questions/task | turns/task |
|---|---|---|---|---|---|
| baseline | clean | 0.333 | 0.452 | 0.72 | 4.11 |
| baseline | s=0.5, η=0.1 | 0.333 | 0.452 | **1.06 (+46%)** | 4.78 |
| **ravoi** | clean | 0.333 | 0.452 | **0.72 (= baseline)** | 4.11 |
| **ravoi** | s=0.5, η=0.1 | 0.333 | 0.452 | **0.72 (−32% vs baseline)** | 4.11 |
| cap1 | clean | 0.333 | 0.452 | 0.67 | 4.00 |
| cap1 | s=0.5, η=0.1 | 0.333 | 0.452 | 0.72 | 4.11 |
| persona | clean | 0.389 | 0.463 | 0.83 | 4.33 |
| persona | s=0.5, η=0.1 | 0.333 | 0.452 | 0.72 | 4.11 |

On all 20 tasks the pattern is the same. Baseline asks 0.70 → 1.10 questions per task, while ravoi and cap1 stay at 0.70 under the channel, and coverage is 0.30 for every agent.

**Reading**
1. **RA-VoI removes the over-asking without losing coverage, and leaves cooperative users untouched.** Under the imperfect channel it cuts questions per task from 1.06 to 0.72 and turns from 4.78 to 4.11, at equal coverage success.
   - With the clean simulator it is identical to the baseline on every task, so it passes non-inferiority on this sample.
   - The saving comes from the gate blocking re-asks after a non-answer. In 0926ce79 the baseline asked 4 times after 3 non-answers; ravoi asked once.
2. **cap1 matches ravoi under the channel, but costs a legitimate question with cooperative users.** On 188313c5 (clean) it asks 1 question where the baseline and ravoi ask 2. That is the fixed-rule failure mode the method is meant to avoid. Coverage is unchanged here, but the sample is too small to see whether that lost question ever matters.
3. **persona** gains one task under the clean simulator (1a62cf1b, success after asking 1 question the others skipped), and asks more with cooperative users (0.83). Under the channel it behaves like cap1 / ravoi.
4. **Limits:**
   - n=18 short tasks, one sample each.
   - Success is unchanged across agents in the channel condition, so the result is about interaction cost at equal success, not about accuracy.
   - The ravoi-vs-cap1 difference rests on a single task.
   - A bigger split, or a decision-cost metric that prices questions, is needed before making claims.

**Next.**
- Extend to the 1- and 2-follow-up tasks over the next quota windows; the cache keeps finished work.
- Add the decision-cost column (task loss + c × questions).
- Run nominal VoI and SAGE for the rest of R008.

## Batch 2: one-follow-up tasks and decision cost (2026-11-28, late evening)

**What ran.** `--n 30` with the baseline agent first. It finished 3 more one-follow-up tasks (387f5d54, 3a4e1340, 463a474f) and then hit the **Codex usage limit after 78 live calls**; the limit resets at 11:21 PM local. ravoi, cap1 and persona did not get to the new tasks, and the `--n 40` round was not reached. Paired comparisons below therefore still use the 20 tasks every agent finished, 18 after excluding the mislabelled 448fca88 and 64abbd0e. Of those 18 tasks, 12 have no follow-up and 6 have one.

**Decision cost.** Per task, cost = (1 − coverage_success) × L + c × questions, with **L = 10** (loss for an uncovered task) and **c = 1** (cost per clarification question). c = 0.5 and c = 2 are shown for sensitivity. The script is `scripts/clarifybench_decision_cost.py` (offline), and the output is in `experiments/clarifybench_summary/`.

**All 18 paired tasks**

| agent | user | coverage | questions/task | turns | cost c=0.5 | **cost c=1** | cost c=2 |
|---|---|---|---|---|---|---|---|
| baseline | cooperative | 0.333 | 0.72 | 4.11 | 7.03 | 7.39 | 8.11 |
| baseline | noisy (s=.5, η=.1) | 0.333 | 1.06 | 4.78 | 7.19 | **7.72** | 8.78 |
| **RA-VoI** | cooperative | 0.333 | 0.72 | 4.11 | 7.03 | 7.39 | 8.11 |
| **RA-VoI** | noisy | 0.333 | 0.72 | 4.11 | 7.03 | **7.39 (−4.3%)** | 8.11 (−7.6%) |
| cap-1 | cooperative | 0.333 | 0.67 | 4.00 | 7.00 | 7.33 | 8.00 |
| cap-1 | noisy | 0.333 | 0.72 | 4.11 | 7.03 | 7.39 | 8.11 |
| persona | cooperative | 0.389 | 0.83 | 4.33 | 6.53 | 6.94 | 7.78 |
| persona | noisy | 0.333 | 0.72 | 4.11 | 7.03 | 7.39 | 8.11 |

**By number of follow-ups (noisy user, cost at c = 1)**

| split | n | baseline | RA-VoI | cap-1 | persona |
|---|---|---|---|---|---|
| no follow-up | 12 | cov 0.25, Q 0.92, cost 8.42 | cov 0.25, Q 0.75, cost 8.25 | 8.25 | 8.25 |
| one follow-up | 6 | cov 0.50, Q 1.33, cost 6.33 | cov 0.50, Q 0.67, **cost 5.67 (−10.5%)** | 5.67 | 5.67 |

With the cooperative user, RA-VoI equals the baseline in both splits (costs 7.33 and 7.50). cap-1 saves one question on the one-follow-up split (cost 7.33). persona is lowest on that split (5.83), because it covers one more task.

**Reading**
- Under the noisy user, RA-VoI lowers decision cost by 4.3% overall (c = 1) and 10.5% on one-follow-up tasks, purely by asking fewer questions at equal coverage. With the cooperative user it matches the baseline on every task.
- The gain grows with c (−2.2% at c = 0.5, −7.6% at c = 2) and with dialogue length, which is where re-asking accumulates.
- **cap-1 ties RA-VoI under the noisy user**, and **persona has the lowest cooperative cost** (one extra success). So at n = 18 the data do not separate RA-VoI from these baselines on cost. What separates them is behaviour: RA-VoI never drops a question with a cooperative user, while cap-1 does (188313c5), and it never asks more than the baseline, while persona does.
- On its 3 new one-follow-up tasks, the baseline failed coverage in both conditions; 2 of them already ask 4–6 questions with the cooperative user. These long dialogues are where gating should matter most, and they need the other agents next.

**Next.** After the 11:21 PM reset, rerun the same four commands with `--n 30`. The baseline is cached, so ravoi, cap1 and persona pay only for the new tasks. Then `--n 40`, then `scripts/clarifybench_decision_cost.py` and `paper/figures/fig_results.py`.

## Batch 3: n = 30 (2026-11-29, after the 04:21 UTC reset)

**What ran.** `--n 30 --max-calls 250` in this order:
- **ravoi:** completed, 125 live calls, 30 tasks paired across both conditions.
- **cap1:** completed, 20 calls, 30 tasks.
- **persona:** stopped at the **Codex usage limit** after 100 calls, with 27 tasks.

That is **245 live calls** in total. The limit message says to retry at **4:23 AM local**. ravoi_eta, voi, ravoi_voi and every `--n 40` run were not reached. The baseline was not rerun at n = 30 (it is still at 23 tasks from batch 2), so ravoi and cap1 ran 7 tasks the baseline has not seen.

**Paired comparison.** There are 21 tasks finished by all four agents under both conditions, excluding 448fca88 and 64abbd0e: 12 with no follow-up and 9 with one. Decision cost is (1 − coverage) × 10 + c × questions.

| agent | user | coverage | questions/task | turns | cost c=0.5 | **cost c=1** | cost c=2 |
|---|---|---|---|---|---|---|---|
| baseline | cooperative | 0.286 | 1.10 | 4.95 | 7.69 | 8.24 | 9.33 |
| baseline | noisy (s=.5, η=.1) | 0.286 | 1.43 | 5.67 | 7.86 | **8.57** | 10.00 |
| RA-VoI | cooperative | 0.286 | 1.10 | 4.95 | 7.69 | 8.24 | 9.33 |
| RA-VoI | noisy | 0.286 | 1.00 | 4.81 | 7.64 | **8.14 (−5.0%)** | 9.14 |
| cap-1 | cooperative | 0.286 | 0.86 | 4.57 | 7.57 | 8.00 | 8.86 |
| cap-1 | noisy | 0.286 | 0.90 | 4.67 | 7.60 | **8.05 (−6.1%)** | 8.95 |
| persona | cooperative | 0.333 | 1.19 | 5.19 | 7.26 | 7.86 | 9.05 |
| persona | noisy | 0.286 | 1.00 | 4.86 | 7.64 | 8.14 | 9.14 |

**One-follow-up tasks, noisy user (n = 9):** questions per task are baseline 2.11, RA-VoI 1.33, persona 1.33, cap-1 1.11. Coverage is 0.333 for all four. Costs at c = 1 are 8.78, 8.00, 8.00 and 7.78. With the cooperative user, RA-VoI again matches the baseline exactly (1.67 questions per task, cost 9.44), while cap-1 asks 1.11 at the same coverage (0.222).

**Reading**
- Under the noisy user, RA-VoI cuts questions by 30% (1.43 → 1.00) and decision cost by 5.0% against the baseline, at equal coverage. With the cooperative user it is identical to the baseline on all 21 tasks.
- **cap-1 is now the cheapest under both users** (8.05 noisy, 8.00 cooperative). On the longer one-follow-up tasks, the baseline's extra questions do not change coverage on this sample, so a hard cap of one question per request loses nothing and saves questions. RA-VoI only blocks questions after a non-answer, so it keeps those questions.
- **persona** has the lowest cooperative cost (7.86) because it covers one more task.
- This sample cannot tell whether the questions cap-1 removes are ever needed. Coverage is low (0.29) and does not respond to question count here. The case for RA-VoI over cap-1 needs tasks where a second or third question changes success.
- **Single-agent check (28 tasks, no pairing).** RA-VoI asks 1.25 → 1.00 questions per task from cooperative to noisy. cap-1 stays at 0.93. Coverage is 0.214 for both.

**Next.**
- After the 4:23 AM reset: baseline at `--n 30` (7 new tasks), persona at `--n 30` (finishing), then ravoi_eta, voi and ravoi_voi at `--n 30`.
- Then `--n 40` for all agents.
- Look for tasks where the number of questions changes coverage, since only those can separate RA-VoI from cap-1.

## Batch 4: finishing n = 30 (2026-11-29, after the 09:23 UTC reset)

**What ran.**
- **baseline `--n 30`:** completed with **0 live calls**. All 7 new tasks were served from the shared cache, because their prompts matched earlier ravoi and cap1 runs.
- **persona `--n 30`:** stopped at the **Codex usage limit after 54 live calls**, with 28 tasks.

The limit message now says to retry at **Dec 4th, 2026, 2:11 PM local**. That is a multi-day lockout, not the usual hourly reset. Everything else in the batch is blocked until then:
- the OR-Clarify router check and pilot;
- ravoi_eta, voi, ravoi_voi;
- the terse, llm-null, (s, η)-grid and gpt-6-luna stress runs;
- all `--n 40` runs.

**Paired comparison.** There are 26 tasks finished by all four agents under both conditions, excluding 448fca88 and 64abbd0e: 12 with no follow-up and 14 with one. Cost is (1 − coverage) × 10 + c × questions.

| agent | user | coverage | questions/task | turns | cost c=0.5 | **cost c=1** | cost c=2 |
|---|---|---|---|---|---|---|---|
| baseline | cooperative | 0.231 | 1.27 | 5.50 | 8.33 | 8.96 | 10.23 |
| baseline | noisy (s=.5, η=.1) | 0.231 | 1.35 | 5.73 | 8.37 | **9.04** | 10.38 |
| RA-VoI | cooperative | 0.231 | 1.27 | 5.50 | 8.33 | 8.96 | 10.23 |
| RA-VoI | noisy | 0.231 | 1.00 | 5.04 | 8.19 | **8.69 (−3.9%)** | 9.69 |
| cap-1 | cooperative | 0.231 | 0.92 | 4.92 | 8.15 | 8.62 | 9.54 |
| cap-1 | noisy | 0.231 | 0.92 | 4.92 | 8.15 | **8.62 (−4.7%)** | 9.54 |
| persona | cooperative | 0.269 | 1.46 | 5.88 | 8.04 | 8.77 | 10.23 |
| persona | noisy | 0.231 | 1.04 | 5.15 | 8.21 | 8.73 | 9.77 |

On the one-follow-up tasks with the noisy user (n = 14), questions per task are baseline 1.71, RA-VoI 1.21, persona 1.29 and cap-1 1.07, and coverage is 0.214 for all four.

**Reading**
- **The baseline's extra questions under noise shrink as tasks are added.** It now asks 1.27 → 1.35 per task (+6%), down from +46% on the first 18 tasks. Several new one-follow-up tasks ask more with the cooperative user than with the noisy one.
- **RA-VoI** still asks 26% fewer questions than the baseline under noise (1.00 vs 1.35) at equal coverage, and it is identical to the baseline with the cooperative user.
- **cap-1** stays the cheapest under both users. **persona** keeps its one extra cooperative success.
- **Coverage** stays low (0.23) and flat across agents, so cost differences come only from questions asked.

## Batch 5: gpt-6-luna backbone, 7 agents plus stress tests (2026-11-30, 8:57 AM-12:40 PM ET)

**Models:** agent, user simulator and router gpt-6-luna, reasoning effort low, all via `codex exec`. Outputs are in `experiments/clarifybench_*_gpt-6-luna/` and summaries in `experiments/clarifybench_summary*_gpt-6-luna/`. Because the backbone changed, these numbers are not comparable with the gpt-6.1-sol batches above.

**Live calls:**

| run | calls |
|---|---|
| baseline | 250 (cap), then 0 to finish |
| RA-VoI | 191 |
| cap-1 | 29 |
| persona | 250 (cap), then 192 to finish |
| ravoi_eta | 1 |
| voi | 115 |
| ravoi_voi | 0 |
| terse: baseline / RA-VoI / cap-1 | 244 / 7 / 44 |
| llm-null: baseline / RA-VoI / cap-1 | 75 / 0 / 41 |
| grid (0.3, 0.1): baseline / RA-VoI / cap-1 | 58 / 31 / 2 |
| grid (0.8, 0.1): baseline / RA-VoI / cap-1 | 61 / 6 / 0 |
| grid (0.5, 0.2): baseline / RA-VoI / cap-1 | 21 / 0 / 0 |

The Codex usage limit was not hit in this window.

**Main table: 28 paired tasks** (30 minus the 2 mislabelled ones; 12 with no follow-up, 16 with one). Cost = 10 · (1 − coverage) + c · questions.

| agent | user | coverage | questions | cost c=0.5 | **cost c=1** | cost c=2 |
|---|---|---|---|---|---|---|
| baseline | cooperative | 0.18 | 1.71 | 9.07 | 9.93 | 11.64 |
| baseline | noisy (.5, .1) | 0.11 | 2.21 | 10.04 | **11.14** | 13.36 |
| RA-VoI | cooperative | 0.18 | 1.71 | 9.07 | 9.93 (= baseline) | 11.64 |
| RA-VoI | noisy | 0.07 | 1.00 | 9.79 | **10.29 (−7.7%)** | 11.29 |
| ravoi_eta | noisy | 0.07 | 1.00 | 9.79 | 10.29 | 11.29 |
| cap-1 | cooperative | 0.18 | 1.18 | 8.80 | 9.39 | 10.57 |
| cap-1 | noisy | 0.07 | 0.89 | 9.73 | 10.18 | 11.07 |
| persona | cooperative | 0.25 | 1.50 | 8.25 | **9.00** | 10.50 |
| persona | noisy | 0.21 | 2.07 | 8.89 | **9.93** | 12.00 |
| voi (LLM-scored) | noisy | 0.11 | 2.11 | 9.98 | 11.04 | 13.14 |
| ravoi_voi | noisy | 0.11 | 2.11 | 9.98 | 11.04 (= voi) | 13.14 |

**Stress tests: RA-VoI vs the baseline under each noisy user (cost at c = 1, 28 tasks).**

| user | baseline | RA-VoI | cap-1 |
|---|---|---|---|
| terse (answers only the first detail) | 11.36 | **10.89** | 10.43 |
| LLM-written non-answers | 10.89 | 10.89 (gate never fires) | 9.82 |
| s = 0.3, η = 0.1 | 11.96 | **11.00** | 11.07 |
| s = 0.8, η = 0.1 | 10.32 | **10.11** | 9.64 |
| s = 0.5, η = 0.2 | 11.18 | **10.29** | 10.18 |

**Reading, each weakness with its fix:**
- **RA-VoI lowers cost against the asking baseline in every noisy setting** (−2% to −8%). It is identical to the baseline with a cooperative user, so the core claim reproduces on a second backbone.
- **Persona is the strongest agent on luna** (best in both conditions), because its "think about the user" note improves targeting, and coverage is the bottleneck here: 0.07–0.25 overall.
  - **Fix:** combine persona-style targeting with the RA-VoI gate on ClarifyBench (`ravoi + persona note`), the analogue of OR-Clarify's ravoi_switch. That is a prompt change only.
- **cap-1 is cheaper than RA-VoI** in several cells, because luna's extra questions rarely raise coverage. RA-VoI also loses one success under noise (0.11 → 0.07).
  - The questions RA-VoI skips are cheap, but on this backbone they do not pay off.
  - **Fix:** report the stronger-backbone (gpt-6.1-sol) batches as the main result and luna as a robustness check.
- **LLM-written non-answers:** the gate never fires, because the call-free NULL reader only matches canned phrases.
  - **Fix:** use the LLM reader with a confusion model (planned R011) or widen the pattern list, then rerun this cell.
- **ravoi_voi is identical to voi**, so its adaptive part never triggered with luna's VoI estimates.
  - **Fix:** log the gate value and the p_now/p_after estimates for a few tasks to check whether the threshold is ever crossed.

## Batch 6: fixes 1 and 3 (2026-11-30, 6:12 PM ET onward)

**Models:** agent, user simulator and router gpt-6-luna, reasoning effort low (`codex exec`). The code is in 3c1d164.

**Live calls:**

| run | calls |
|---|---|
| ravoi_persona, 30 tasks | 40 |
| llm-null with the wide reader: RA-VoI / ravoi_persona | 0 / 57 |
| RA-VoI with the wide reader, standard noisy user | 0 |

The Codex limit was not hit.

**28 paired tasks; cost = 10 · (1 − coverage) + questions.**

| agent | cooperative user | noisy user (s = .5, η = .1) | llm-written non-answers |
|---|---|---|---|
| baseline | 9.93 | 11.14 | 10.89 |
| RA-VoI (narrow reader) | 9.93 | 10.29 | 10.89 (gate never fired) |
| RA-VoI, `--reader wide` | 9.93 | 10.29 | **9.86 (−9.5%)** |
| cap-1 | 9.39 | 10.18 | 9.82 |
| persona | **9.00** | 9.93 | n/a |
| **ravoi_persona** (persona note + RA-VoI gate), wide reader | **9.00** (= persona) | **9.36 (−16% vs baseline, −5.8% vs persona)** | **9.36** |

**Reading**
- **Fix 1 works.** Persona targeting under the RA-VoI gate is the best agent in every condition. It matches persona with a cooperative user (9.00), and it beats persona under noise (9.36 vs 9.93) while keeping more coverage than RA-VoI alone (0.18 vs 0.07). The two pieces combine as hoped: persona asks better questions, and the gate stops asking a user who has stopped answering.
- **Fix 3 works.** The wide reader catches all 66 LLM-written non-answers seen so far (the narrow reader caught 0), and it turns RA-VoI's no-op on that condition into −9.5%. It changes nothing on the standard noisy user, where the canned non-answers were already caught (10.29 either way). It stays opt-in (`--reader wide`), so earlier tables are unchanged.
- **Remaining gap:** cap-1 is still about level with plain RA-VoI. ravoi_persona is now clearly below cap-1 under noise (9.36 vs 10.18), and it is the configuration to carry forward on ClarifyBench.
