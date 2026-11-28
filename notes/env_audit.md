# Environment audit (P4.1), first pass 2026-11-28

| env | where | size | how outcomes are scored | user simulator | plug point for `channels.py` |
|---|---|---|---|---|---|
| ClarifyBench (SAGE-Agent) | `external/ClarifyBench/ClarifyBench/{ClarifyBench_A,E,I}` + `sample` | A split: 214 task JSONs; E+I together ≈ 390 entries | **Programmatic.** `simulation/evaluation.py` matches tool calls and params against `ground_truth_tool_calls`, with state-based success, coverage success, exact match, and question / conversation metrics. No LLM judge for the outcome. | LLM simulator (`llm/simulation.py`) that holds `user_intention` and answers whenever the information is available (SAGE App. C.1.2, Eq. 16): an oracle-like channel | wrap the simulator reply: with prob 1−ρ−μ return a NULL / evasive reply, with prob μ answer from a perturbed intention |
| AskBench (AskMind / AskOverconfidence) | code `external/askbench/ask_eval`; data HF `jialeuuz/askbench_bench` | to check after fetch | **LLM judge** both simulates the user and grades (checklist coverage of `required_points` / `misleading_points` plus final correctness) | the same judge model | judge prompt + post-filter on its reply; weaker for headline claims because the outcome is judge-scored |
| OR-Clarify | HF `AIOR-Research/OR-Clarify` | to check | solver feasibility / objective (executable) plus an LLM judge for slot recovery (per Ask2Decide's related work) | to check | to check |
| CAmbigNQ | source not confirmed | 5,653 questions | reference answers | none (static) | needs our own simulator |
| RegretBench | github.com/ngocminhta/RegretBench | — | regret vs semantic reference | persona-conditioned: cooperative / vague / contradictory | use as the **independent** simulator family for E10 |

## Blockers
- Hugging Face is not reachable from the cloud sandbox or from the device VM. Run `uv run python -I scripts/fetch_data.py` on your own machine to fill `data/raw/`.

## Next
- After fetching: record split sizes and licences here, and check whether OR-Clarify's scoring can run without an LLM judge.
- Read `external/ClarifyBench/llm/simulation.py` and write the channel wrapper (P4.3b).
