# RC-FB: fallback paper if the cross-session LLM replication fails (outline, 2026-12-01)

**Trigger:** RC-WP3 (real LLM dialogues, held-out tasks, independent personas) does not reproduce a ≥10% gain over the cap-with-carry-over control on any format-dependent population.

**Title (working):** *Asking Again Is Not Free: Over-Asking and Question-Format Sensitivity in LLM Clarification.*

**Claims that survive on current evidence (each with its source):**
1. Standard clarifying agents respond to non-answers by asking more: +46% questions per task on 18 ClarifyBench tasks, at unchanged task success (`notes/clarifybench_pilot.md`).
2. A one-question cap is a strong control: in the sandbox it beats every single-session adaptive arm on the mixed population (9.19 vs 9.87 for shared-s RA-VoI; `notes/rescue_matrix.md`), and cap and shared-propensity RA-VoI are within 0.7% of each other once both carry state across sessions (8.74 vs 8.68).
3. The cap overpays on cooperative users (+20.6% vs nominal VoI).
4. Per-format answerability helps only where formats differ: −12.0% on closed-only users, −4.9% on a mixed population, +0.4% with no format effect (session 6; `paper/figures/fig_howtoask.py`).

**Sections:** problem and prior work (Ask2Decide, SAGE, ClarifyAgent) · formal sandbox and the collapse of max-min robustness · matched-format protocol (`src/rclarify/formats.py`) · results with the cap as the lead baseline · negative result on mixed populations · limitations (synthetic channels, single backbone).

**Honest status:** this is a Findings-level or short-paper outline. It has no method headline, so it is submitted only if the replication fails.
