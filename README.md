# robust-clarify

ACL 2027 Paper 4 (Dialogue & Interactive Systems): *The Risk of Asking: Robust Value of Information for LLM Clarification under Imperfect User Feedback.*

- [PLAN.md](PLAN.md): the implementation plan, phases, go/no-go criteria and experiment matrix
- [notes/research_plan.md](notes/research_plan.md): goals, objectives, success criteria, experiment plan, what to borrow from each paper, SOTAs to beat
- [notes/literature.md](notes/literature.md): competitor map and what to extract from each paper
- `papers/manifest.csv`: paper list; `python -I scripts/fetch_papers.py` downloads them to `papers/pdf/` (gitignored)
- `scripts/fetch_data.py`: AskBench / OR-Clarify from Hugging Face into `data/raw/`
- `external/`: shallow clones (gitignored, not to be modified): `ClarifyBench` (SAGE-Agent), `askbench`

## Setup
```bash
uv sync
uv run pytest
```
