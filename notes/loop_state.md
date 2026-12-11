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
| r1 | Codex 6.1 medium (stdin prompt, no tools; first file-reading run hung ~48 min) | **3/10** | pooled plug-in + tuned scalar penalty; question-count/heterogeneity factorial; vary shared mu; freeze held-out protocol | actions 1-2 done (notes/round2_results.md): scalar penalty == TV-robust == oracle in homogeneous channel; no headroom under heterogeneity; claim not supported synthetically |
| r2 | Codex 6.1 medium (stdin, tools off) | **4/10** | equivalence margin + paired CIs; mechanism split; paired held-out LLM-channel falsification pilot; separate estimation from evaluation; headroom gate first; narrow claims | done on CPU: scripts/precheck_round3.py, notes/round2_results.md corrections, notes/pilot_v2_protocol.md draft; LLM pilot not started |
| r3 | Codex 6.1 medium (stdin, tools off) | **5/10** | transfer to unseen channels untested; define estimand/unit/aggregation; justified benefit+harm margins and power with family dependence; 2x2 mechanism with interaction; deterministic parsing + full ledger | done on CPU: precheck_round4 (frozen correction fails across reliability levels: truthful +0.157; 2x2 interaction +0.008). Next: reliability-conditioned correction, power sim |
| r4 | Codex 6.1 medium (stdin, tools off) | **6/10** | largest defect: deployment-observable reliability signal undefined (mis_hat uses identifiable mistaken replies); need separate LLM dev families; consolidate protocol; power under systematic correlated errors; TV wording 'no material advantage observed' | done: precheck_round6 (systematic family-level bias). Result: correction fragile; see notes/round6_results.md |
| r5 | Codex 6.1 medium (stdin, tools off) | **7/10** | s_hat ablation + confidently-wrong forecasts; fix headroom sign and power target; deployment-observable eligibility rule; LLM dev observations needed for 8 (negative result acceptable) | CPU fixes applied in pilot_v3_protocol.md; remaining gap needs LLM dev calls (budget rules, user confirmation for API; local models only) |
| r6 | Codex 6.1 medium (stdin, tools off) | **7/10** | penalty formula/clipping; confidently-wrong stress consistent with s_hat; nested CV; eligibility; power with tuning variance; CPU path to 8 = narrower simulation/decision-analysis contribution | done in v3.2 + src/rclarify/reliability.py (4 tests pass). GPU full (13 MiB free), scoring skipped |
| r7 | Codex 6.1 medium (stdin, tools off) | **7/10** | paired CIs; fresh evaluation after adaptive rounds; replace stale primary; power for frozen controllers; confident_wrong vacuous; LLM evidence still needed | done: round 8 (frozen controllers, paired CIs, power), v4 protocol; GPU 178 MiB free, scoring skipped |
| r8 | Codex 6.1 medium (stdin, tools off) | **7/10** | selection exploratory (disclose all configs); power wording overstated; need mechanism + sensitivity map + adjusted secondaries | done: round 9 (confident-wrong stress), round 10 (map + ask->stop mechanism), protocol v4.2. Next: equal-harm frontier TV vs penalty with CIs, then r9 |
| r9 | Codex 6.1 medium (stdin, tools off) | **7/10** | fresh-family frozen transfer with independent channel mechanism is the highest-value addition; report achieved test harm; freeze one primary controller; reword (conditioning unvalidated; tested confident-wrong only; all observed changes were ask->stop flips) | plateau at 7: further tuning on shared families adds little. Next: OpenDomainQA adapter as fresh-family source (needs adapter build), freeze constant penalty as primary |
| r10 | Codex 6.1 medium (stdin, tools off) | **7/10** | CPU mechanism decomposition (avoided harmful vs suppressed beneficial asks; exact-channel control); bound wording; one authoritative v5 spec. LLM not required for 8 | done: round 13 (decomposition), pilot_v5_protocol.md, history file |
| r11 | Codex 6.1 medium (stdin, tools off) | **8/10** | none substantive; two wording fixes (inside flip band; sampling error not bias vs variance), applied | **LOOP STOPPED: target 8/10 reached 2026-12-03** (provisional, same-family review, simulation-only; no LLM calls made) |

## Pending side task
Score the other four models (SmolLM2-1.7B, SmolLM3-3B, Qwen2.5-1.5B, Falcon3-3B) once their downloads finish:
`scripts/score_local_models.py` (hard cap 8 local calls per model, no API spend). Skip while GPU free memory < 5000 MB.

## Model scoring log (side task; capped 8 local calls per model, no API)
- 2026-12-03 pass 1 (linguarisk venv, torch 2.6.0+cu124): microsoft/Phi-4-mini-instruct, 8 calls, JSON-belief parse rate 0.5, truncation 0,
  0.34 tok/s, peak VRAM 7,348 MB of 8,188 MB -> unusable at fp16 on the 4060 (would need quantisation). No results file was written for the rest of that pass.
- Pass 2: Qwen3-1.7B, Qwen2.5-1.5B, Qwen2.5-3B, SmolLM3-3B all SKIPPED: another process held the GPU (free 3,584 MB < 5,000 MB threshold).
  SmolLM2-1.7B and Falcon3-3B still have incomplete downloads (862 MB and 10 MB, unchanged for hours). Retry when the GPU is free:
  `PYTHONPATH=src ../linguarisk/.venv/Scripts/python.exe scripts/score_local_models.py --models "Qwen/Qwen3-1.7B,Qwen/Qwen2.5-1.5B-Instruct,Qwen/Qwen2.5-3B-Instruct,HuggingFaceTB/SmolLM3-3B" --max-new-tokens 160`

- 2026-12-03 pass 3 (GPU free 7,956 MB): Qwen3-1.7B parse 0.0 (all truncated, thinking mode needs larger max_new_tokens or no-think), Qwen2.5-1.5B parse 1.0 (17.5 tok/s, 2,964 MB), Qwen2.5-3B parse 0.75 (13.3 tok/s, 5,920 MB), SmolLM3-3B parse 0.0 truncation 1.0. 8 calls each, local only. SmolLM2-1.7B and Falcon3-3B downloads still incomplete. Candidates for the pilot: Qwen2.5-1.5B and Qwen2.5-3B.
