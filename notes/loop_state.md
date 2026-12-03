# ARIS review loop state (Robust-Clarify one-question track)

Goal (user, 2026-12-03): keep iterating with ARIS (Codex 6.1 medium via codex.exe exec) and the HKUSTDial
Supervisor-Skills (idea-evaluator, kill-argument, deep-research, paper-writer) until the reviewer rates the work >= 8/10.
No stop before that. Each round: Codex review -> parse numeric score -> act on its top actions -> CPU-only checks ->
commit + push -> update this file. LLM/model runs stay inside the budget rules (hard caps, ledger, local only unless
the user hands over a key). Local model scoring waits for downloads + free GPU (5.6/8 GB was in use at 2026-12-03 04:20).

Codex call (read-only, medium, never above high):
  "C:/Users/nigel/.codex/plugins/.plugin-appserver/codex.exe" exec -m gpt-6.1-sol -c model_reasoning_effort=medium -s read-only
  -C <repo> -o notes/reviews/codex_review_<date>_rN.md "<prompt ending with: finish with a line 'SCORE: x/10'>"

## Rounds
| round | reviewer | score | top actions | status |
|---|---|---|---|---|
| r1 | Codex 6.1 medium | pending (running in background 2026-12-03) | - | - |

## Pending side task
Score the other four models (SmolLM2-1.7B, SmolLM3-3B, Qwen2.5-1.5B, Falcon3-3B) once their downloads finish:
`scripts/score_local_models.py` (hard cap 8 local calls per model, no API spend). Skip while GPU free memory < 5000 MB.
