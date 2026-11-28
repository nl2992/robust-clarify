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
