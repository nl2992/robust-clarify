# LLM budget for the rescue runs (set 2026-12-01)

**Rules (user, 2026-12-01):** Codex quota only; no expensive models; budget stated before each stage.
- Models: agent and user simulator both `gpt-6-luna`, `--effort low` (the setting of every earlier luna run). No `gpt-6.1-sol`, no DeepSeek.
- Every stage runs with a hard `--max-calls`; the provider raises `CodexBudgetExceeded` at the cap and `CodexUsageLimit` at the plan limit, and the run resumes from cache (`experiments/results/llm_cache/`, 3,671 entries). Never rerun a stage with a new prompt format without saying so, because that voids the cache.
- Live calls are logged in each run's `summary.json` (`codex.live_calls`, `cache_hits`) and copied into the ledger below.
- Stage order is cheapest first. A stage is skipped if the previous one already decides the question.

## Reference costs (from earlier luna runs, same 30 tasks × 2 conditions)
| run | live calls | cache hits |
|---|---|---|
| cap-1 agent | 29 | 502 |
| (gate and cap agents only cut dialogues short, so they replay cached prompts) | | |

## Stage plan
| stage | purpose | hard cap | expected |
|---|---|---|---|
| S1 | cap k = 2, 3, 4 on ClarifyBench (RC-WP2b): only tasks with more than k questions diverge from cache (clean: 6 of 30 tasks ask ≥ 5) | 40 per k, 120 total | 20-60 |
| S2 | OR-Clarify cap sweep, scaffolded, luna | 40 | ~10 |
| S3 | matched-format pilot (RC-WP1) on 8 tasks × 3 formats × 2 personas, only after S1 and S2 | 100 | to be measured on 2 tasks first |
| S4 | cross-session replication (RC-WP3), decided after S3 | not set | not set |

## Ledger (live calls actually used)
| 2026-12-01 | S1 cap k=2, run 1 | 40 | stopped at cap, 23 of 30 tasks paired, 395 cache hits (wall 8 min) |

**Revision after run 1.** Estimate of 20-60 calls for the whole k = 2..4 sweep was wrong: k = 2 alone used 40 calls for the 23 easiest tasks, and the 7 left are the multi-request tasks where a cap bites. New plan: finish k = 2 with a further cap of 50 (S1 for k = 2 totals ≤ 90). Then decide k = 3 from the measured per-task cost; k = 4 only if k = 3 was cheap. Partial results are not analysed (first 23 tasks by fewest follow-ups would bias toward easy tasks).

## Second backbone (DeepSeek), accounted but not active
The user offered a DeepSeek key (2026-12-01, not yet handed over; it is on their clipboard). Plan: a provider shim `src/rclarify/llm/deepseek_provider.py` that reads `DEEPSEEK_API_KEY` from the environment only, never writes it to a log, cache or file, shares the same call budget and cache layout, and uses the cheap chat model. It stays unused until the user confirms in chat which key to use (an environment variable of that name is already set on this machine; I have not used it and do not know whether it is the intended one). Purpose: the third and fourth backbone the gate needs (≥ 3 materially different models), after S1 to S3 results exist. Budget when activated: set in tokens and calls before the first call, and recorded in this ledger.
| 2026-12-01 | S1 cap k=2, run 2 (resume) | 50 | 17 live calls, 24 cache hits, 30 of 30 tasks paired, wall 5.5 min. k=2 total 57 live calls |

## DeepSeek activated (2026-12-02)
The user asked for the key on their clipboard to be saved as an environment variable and used when necessary. It is stored as the user-level variable `DEEPSEEK_API_KEY` (it replaced an older user-level value; a different key is still set at process level in sessions started before this). The key is never printed, logged or written to a repo file. Models listed by the API: `deepseek-flash` (default here) and `deepseek-v4-pro` (not used: expensive). Use only for a second or third backbone after the Codex stages, with a hard call cap set in this ledger first. A fresh `claude` session picks up the new value; within an older session read it from the user-level variable at call time.
| 2026-12-02 | S3 flawed v0: 2 needs × 2 personas × 5 questions | 25 | 20 live calls WASTED: the simulator prompt named the winning option, so every reply revealed it (design flaw, caught on audit; raw file kept as `experiments/format_pilot/replies_v0_flawed.csv`). Measured cost: 10 calls per need |
| 2026-12-02 | S3 v1 (vague-goal vs specified persona): needs 0-1 | 25 | 20 live calls, 0 cache hits (10 per need). S3 total so far 40 of 100 (20 wasted) |
| 2026-12-02 | S3 v1: needs 2-6 | 55 | 50 live calls (all new). S3 total 90 of 100 incl. 20 wasted; 10 unspent |
| 2026-12-02 | S3 DeepSeek backbone (deepseek-flash): needs 0 smoke + 1-6 | 12 + 65 | 70 live calls (10 + 60); S3-DeepSeek total 70 of 90. Codex S3 stays at 90 of 100 |
| 2026-12-02 | S3 DeepSeek persona sensitivity (vague_recog) | 40 | 35 live calls. DeepSeek total 105 live calls across three runs (cap 90 for the backbone run plus 40 for this approved sensitivity run). Codex unchanged at 90 of 100 |
| 2026-12-02 | S3 semantic judge v0 (deepseek-flash, max_tokens 16) | 200 | 175 calls WASTED: reasoning tokens used the whole budget, every output empty, parser defaulted to all four options (my bug). File kept as semantic_v0_EMPTY_OUTPUTS.csv. DeepSeek total now 280 |
| 2026-12-02 | ClarifyBench no-question control (agent never), run 1, gpt-6-luna | 60 | 60 live calls used, stopped at cap with 27 of 30 tasks (25 paired); NOT analysed. Resumed below |
| 2026-12-02 | ClarifyBench no-question control (agent never), run 2 (resume) | 40 | 31 live calls, 30 of 30 tasks. Control total 91 live calls |
| 2026-12-02 | S3 semantic judge v1 (deepseek-flash, 1500/4000 tokens, 3 parallel workers + main) | 160 + 3x60 | 201 live calls (cache entries minus 105 simulator and 175 wasted v0). 175 replies decoded, 13 still empty (listed in semantic_empty.txt). DeepSeek total: 481 |
| 2026-12-02 | HELD-OUT replication frozen: declaration + file hashes in notes/heldout_manifest.json before any held-out call. Plan: Codex sim <=120 + reader <=130; DeepSeek sim <=120 + reader <=130 |
| 2026-12-02 | HELD-OUT simulators: gpt-6-luna 112 calls, deepseek-flash 112 calls (cap 120 each). Reader of deepseek replies by gpt-6-luna: 112 calls, 0 empties. Reader of luna replies by deepseek-flash: first attempt at 1500/4000 tokens failed (3 of 4 empty); DEVIATION 1 documented, restarted at 12000/16000 tokens |
| 2026-12-02 | HELD-OUT reader of luna replies (deepseek-flash, 12000/16000 tokens): 113 live calls, 2 empties, total held-out DeepSeek calls: 112 sim + 113 reader (+ about 8 in the discarded partial); Codex: 112 sim + 112 reader |

## Hard-cap real-agent arms (declared 2026-12-02 before any call; user approved)
Hard versions of the no-question and cap-1 arms: after the cap, the agent is re-prompted with up to two stricter notes, and a question that still comes is discarded (task ends with an action-free final_answer), so no question can reach the user after the cap. Agent and simulator gpt-6-luna at low effort, the same 30 ClarifyBench tasks and the same clean/noisy channels as the soft arms. Prompts for the first block are identical to the soft arms, so most calls are cache hits. Caps: hardnever 60 live calls, hardcap1 60 live calls. If a stage reaches its cap it stops and resumes from cache after the plan is revised here.
| 2026-12-02 | Hard-cap arms v0 (hardnever, hardcap1) | 60 + 60 | 0 live calls, 451 and 531 cache hits. NOT HARD: the 18 and 28 remaining questions came from ClarifyBench's tool-error path (`_handle_error`), which the first hard class did not cover. Results kept in experiments/discarded_hardcap_v0/. Fix: the hard class now also discards error-path questions after the cap (new test). Re-run caps revised to 80 live calls each (error-path blocking makes agents continue after failed tool calls, which adds reasoning calls) |
| 2026-12-02 | Hard-cap arms v1 (error path blocked): hardnever | 80 | 11 live calls, 410 cache hits, 30 of 30 tasks, 0 questions |
| 2026-12-02 | Hard-cap arms v1: hardcap1 | 80 | 20 live calls, 483 cache hits, 30 of 30 tasks, 42 questions in 60 runs. Total for the hard arms: 31 live calls on gpt-6-luna (plus 0 in v0) |

## OR-Clarify hard no-question control (2026-12-02)
| 2026-12-02 | OR-Clarify hard no-question (kind never), 20 cases, scaffold | 0 | 0 live calls: the agent never reaches the client; plan call is a cache hit. Cap-1 in OR-Clarify was already hard (loop breaks after one question). Cost 12.05 both channels. |

## PrecisionTrap pilot_v1 (declared 2026-12-03 before any call; LOCAL open models, no API/Codex quota)
Plan: 24 discovery bases x 8 variants x 3 local families (Qwen2.5-3B-Instruct, Phi-4-mini-instruct, SmolLM3-3B) x 4 arms (B0-B3) = 2,304 primary calls. Hard cap 2,500 (spare 196 for infra retries and the declared truncation sensitivity), enforced in code by precisiontrap/runner_guard.py with ledger precisiontrap/artifacts/runs/pilot_v1/call_ledger.jsonl. If the cap is hit: log here, amend, do not analyse partial results. NOT LAUNCHED: needs user sign-off and the human audit.
| 2026-12-03 | PrecisionTrap pilot_v1 frozen (draft, pending sign-off) | 2500 | 0 calls made |

## StatValid P1 pilot (declared 2026-12-03 before any call; LOCAL Ollama, no API/Codex quota)
Plan: 120 tasks x 2 models (llama3.2:3b, phi4-mini) x 7 calls = 1,680. Hard cap 1,760 attempts (all attempts incl. errors, smoke, resumes), enforced in code by statvalid/runner.py (`max_calls`), ledger statvalid-atlas/artifacts/runs/p1-1299132d/cache.jsonl. If the cap is hit: log here, amend, do not analyse partial results.
| 2026-12-03 | StatValid P1 frozen | 1760 | 0 calls made yet |
| 2026-12-03 | StatValid P2 (conditional): score the 4 additional local models once downloads finish; 120 tasks x 7 calls x 4 = 3,360 planned, cap 3,440 (frozen by scripts/freeze_p2.py when tags exist; waiter scripts/await_models.py). LOCAL only. | 3440 | 0 calls made |
| 2026-12-03 | StatValid P2 amended: one config per model (qwen3.5:4b, gemma3:4b, smollm3:3b, qwen2.5:3b), 840 planned + 40 reserve each = cap 880 each, 3,520 total (was 3,440 as one run). Runs wait for free GPU (another job on the GPU) and a 1-call preflight. LOCAL only. | 3520 | 0 calls made |

## Pilot v5 dev forecaster (2026-12-03), local models only, no API
Code: `src/rclarify/llm_forecast.py` (hard-capped `CallLedger`, deterministic parser, seeded paraphrase samples), `scripts/run_dev_forecast.py`, `tests/test_llm_forecast.py` (7 pass, fake backend).
Planned dev smoke: Qwen2.5-1.5B-Instruct, 3 dev-bucket tasks x question 0 x m=5, hard cap 60 live calls, ledger in `experiments/llm_dev/`. Not yet run: GPU free 9 to 2,493 MB, below the 5,000 MB guard. Calls used so far: 0.
| 2026-12-03 | pilot v5 dev: human-pack forecast, Qwen2.5-1.5B-Instruct (local, no API) | 500 | 500 live calls, 23% unparseable, wall 2,805 s; ledger `experiments/llm_dev/pack_ledger_Qwen2.5-1.5B-Instruct.jsonl`. Total pilot-v5 calls so far: 500 (planned 60-call smoke was not run separately) |
| 2026-12-04 | pilot v5 dev: human-pack forecast, Qwen2.5-3B-Instruct (local, no API) | 500 | 500 live calls, 0.8% unparseable, wall 1,731 s; ledger `experiments/llm_dev/pack_ledger_Qwen2.5-3B-Instruct.jsonl`. Total pilot-v5 calls so far: 1,000 |
