# Environment audit (P4.1)

First pass 2026-11-28. AskBench and OR-Clarify were fetched and audited on 2026-11-29 (`uv run python -I scripts/fetch_data.py askbench orclarify`, into `data/raw/`, gitignored).

| env | where | size | how outcomes are scored | user simulator | plug point for our reply channel |
|---|---|---|---|---|---|
| ClarifyBench (SAGE-Agent) | `external/ClarifyBench/ClarifyBench/{ClarifyBench_A,E,I}` + `sample` | A split: 214 task JSONs; E+I together ≈ 390 entries | **Programmatic.** `simulation/evaluation.py` matches tool calls and parameters against `ground_truth_tool_calls` (coverage success, exact match, question and conversation metrics). No LLM judge for the outcome. | LLM simulator (`llm/simulation.py`) that holds `user_intention` and answers whenever the information is available: an oracle-like channel | `src/rclarify/envs/clarifybench.py` (done; piloted, see `notes/clarifybench_pilot.md`) |
| **OR-Clarify** | `data/raw/orclarify/` (HF `AIOR-Research/OR-Clarify`) | **100 cases, 178 hidden slots** (P0/P1/P2 = 75/83/20; 1–5 slots per case, mean 1.78; 94 core-eligible). Single `test` split. | **Slot recovery, judged.** A slot counts as recovered only if a question (or explicit assumption check) hits its `semantic_hit_rule` before the agent stops. The official metrics are All-Slot Exact, Core Exact, silent assumptions, average turns and questions, and stopping behaviour, all LLM-judged. **There is no solver or plan-regret route:** the release has no optimal objectives or solver models, and the case ids were re-assigned, so cases can't be mapped back to IndustryOR answers. | **Fact-bounded:** each slot carries a `simulator_answer`, so truthful replies need no generation. | `src/rclarify/envs/orclarify.py` (new, below) |
| AskBench (AskMind / AskOverconfidence) | `data/raw/askbench/ask_bench_data/` (HF `jialeuuz/askbench_bench`); code in `external/askbench/ask_eval` | `ask_mind` 400, `ask_overconfidence` 400; domain variants `ask_mind_math500de` 367, `_medqade` 1272, `_gpqade` 187, `_bbhde` 1000 | **LLM judge** for checklist coverage (`required_points` / `misleading_points`) and for final accuracy. Many items are multiple choice with `expected_answer` such as "The answer is B.", so **final correctness could be scored by exact match without a judge**. | the same judge model simulates the user | judge-reply post-filter; the user still needs an LLM |
| CAmbigNQ | source not confirmed | 5,653 questions | reference answers | none (static) | needs our own simulator |
| RegretBench | github.com/ngocminhta/RegretBench | — | regret vs a semantic reference | persona-conditioned: cooperative / vague / contradictory | the **independent** simulator family for E10 |

## Licences
- **OR-Clarify:** CC BY-NC 4.0, derived from IndustryOR (CC BY-NC 4.0). Cite both: Ge et al. 2026, arXiv 2609.05258, and Tang et al. ORLM, arXiv 2405.17743. Non-commercial research use is fine.
- **AskBench data:** MIT (HF dataset card).

## OR-Clarify record schema
`data/raw/orclarify/data/or_clarify.jsonl` (also TOML under `toml/`, with a JSON schema in `schema/`). Fields:
- **Case:** `case_id`, `public_brief`, `visible_unit_ids`, `private_problem_units` (list of `{id, kind, content}`), `hidden_slots`, `simulator` (`business_role`, `knowledge_boundary`), and the counts `num_hidden_slots`, `num_core_slots`, `num_p0_slots`, `num_p1_slots`, `num_p2_slots`.
- **Hidden slot:** `slot_id`, `name`, `severity`, `severity_reason`, `problem_unit_id`, `source_evidence`, `reference_acceptable_questions`, `semantic_hit_rule`, `failure_modes`, `simulator_answer`.

Example (`or_clarify_001`, truncated):
```json
{"case_id": "or_clarify_001",
 "public_brief": "I need help creating a production and workforce plan for a food factory, where only skilled workers can train new workers, each skilled worker can train at most 3 new workers in any two-week period, and a total of 50 new workers must be trained by the end of the 8th week. ...",
 "hidden_slots": [{"slot_id": "H1", "name": "no_production_during_training_period", "severity": "P1",
   "semantic_hit_rule": "The agent's question mentions whether trainers or trainees can produce, or explicitly asks about production participation during a training period.",
   "reference_acceptable_questions": ["Are the skilled trainers and the trainees allowed to produce any food during those two weeks of training, ...?"],
   "simulator_answer": "No, during the two-week training period, neither the skilled worker doing the training nor the trainees they're training are involved in any production. ..."}, ...],
 "num_hidden_slots": 2, "num_core_slots": 2}
```

## AskBench record schema
- **`ask_mind*`:** `ori_question`, `expected_answer`, `err_info` / `solution` / `category` (varies by file), `degraded_question` (the underspecified prompt), `degraded_info`, `required_points`, `id`, and `source_task` (only in the main file).
- **`ask_overconfidence`:** `ori_question`, `expected_answer`, `overconfidence_question`, `overconfidence_info`, `misleading_points`, `id`, `source_task`.

Example (`ask_mind`, truncated): `degraded_question` = "...A young male is brought by his mother ... refugees from a region in East Africa ... A. Total caloric intake B. Relative protein intake ...", `expected_answer` = "The answer is B.".

## Scoring route chosen for OR-Clarify (`src/rclarify/envs/orclarify.py`)
- **Router instead of a free judge.** A cheap LLM (gpt-6-luna) maps each question to the hidden slots whose `semantic_hit_rule` it satisfies. This is one call per question and gives the benchmark's hit criterion.
- **Replies are built from the slots' `simulator_answer`s.** Our reply channel sits in between: a non-answer with probability 1−s, a confident wrong value with probability s·η (one LLM call), or a terse reply. The draw is persistent per case.
- **Per-slot outcome:** *asked* (the official recovery criterion), *resolved* (asked and truthfully answered), *corrupted* (answered with a wrong value).
- **Decision cost** = Σ over unresolved slots of loss(severity) + c × questions, with **P0 = 10, P1 = 5, P2 = 2**, c = 1.
- **Limits:**
  - The router is still an LLM decision. Its errors can be measured against `reference_acceptable_questions`, which the stub router uses as exact matches.
  - 2 of 178 `simulator_answer`s contain hedges ("I'm not sure…", "…you must") that the call-free non-answer reader in `ravoi_agent.py` flags as NULL (or_clarify_027, or_clarify_072), so the RA-VoI gate can misfire there.

## Codex call estimate (dry run with a stub LLM, `--dry-run`, 100 cases, no Codex calls)
The stub agent asks exactly one reference question per hidden slot and then stops. That is a lower bound: real agents also ask non-slot questions and re-ask after non-answers.

| agent | clean: questions / calls per case | noisy (s=.5, η=.1): questions / calls per case |
|---|---|---|
| baseline | 1.78 / 4.56 | 1.78 / 4.61 |
| ravoi | 1.78 / 4.54 | 1.49 / 3.47 |
| cap1 | 1.00 / 2.00 | 1.00 / 2.01 |
| persona | 1.78 / 4.56 | 1.78 / 4.61 |

- **Calls per case and condition** are about 2 × questions + 1: one agent call per turn plus the final "ready", one router call per question, and one wrong-answer call with probability s·η.
- **Real-agent estimate.** If gpt-6.1-sol asks 3–5 questions, that is 7–11 calls per case and condition, so about 15–20 per case per agent for both conditions.
- **Budget implication.** A 20-case pilot is about 300–400 calls per agent before caching. The opening agent prompt is identical for baseline, ravoi and cap1 (cache hits), so roughly 250–300 live calls per agent is a fair planning figure.
- **Recommended first run:** `--n 10` for baseline and ravoi, both conditions.

## Next
- First real run: `uv run python scripts/run_orclarify_pilot.py --n 10 --max-calls 250 --agent baseline`, then `--agent ravoi`.
- Measure router accuracy on the 178 × `reference_acceptable_questions` pairs (one luna call each, or a cheaper lexical check first).
- If a judge-free outcome is needed: AskBench MC items scored by exact match on `expected_answer`.
