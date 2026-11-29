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
