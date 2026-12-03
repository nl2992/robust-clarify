# Held-out replication: frozen declaration (2026-12-02, before any held-out reply exists)

Origin: the independent review (`RESEARCH_REVIEW_EMPIRICAL.md`, "smallest additional package"). The original 7 needs are development data only. Nothing below may change after the first held-out call.

## Design
- **Needs:** 12 new needs, 4 options each, in `data/processed/format_needs_heldout.json` (hash in `heldout_manifest.json`). The true option is `index mod 4`, so each option position is the truth 3 times. Goals never name an option.
- **Formats:** open, multiple choice, binary pair (two yes/no questions that fix the option). The confirmation format is excluded because it is a coarsening and not part of the matched comparison.
- **Personas:** `vague` (goal only) and `vague_recog` (goal, and "you would recognise the right option if you saw it among options") on all 12 needs; `specified` (knows the option) on needs 0, 3, 6, 9 as a control (every option position once). Both vague wordings are fixed in `run_format_pilot.user_prompt` and are crossed with both backbones, as two conditions. `vague_recog` is a condition, not a fix for a failed result.
- **Backbones (simulated user):** gpt-6-luna through Codex (low effort) and deepseek-flash through its API (temperature 0, max_tokens 512). One draw per cell. 112 calls each (12 needs × 2 personas × 4 questions + 4 needs × 4 questions).
- **Reader (blind judge, cross-family):** replies simulated by gpt-6-luna are judged by deepseek-flash, and replies simulated by deepseek-flash are judged by gpt-6-luna, so no judge reads its own family's replies. The prompt is `PROMPT` in `scripts/judge_format_replies.py`. Empty outputs are retried once, then listed and excluded from informativeness counts and treated as "no information" in the replay.
- **Parser (secondary):** `run_format_pilot.grade`, strict mode.

## Policies and endpoints (`scripts/replay_heldout.py`)
Budget 3 question units (open 1, choice 1, binary pair 2). Cost = question units + 10 × (1 − [truth in S]/|S|), S the options still possible.
- Fixed policies: answer now, open only, choice only, binary pair only, choice then binary, open then choice.
- **Dev-selected fixed sequence:** the sequence with the lowest mean cost on the 7 development needs (same backbone and persona; `vague_recog` on gpt-6-luna uses the `vague` development data, which is the only one that exists), applied to the 12 held-out needs. Ties: shorter, then alphabetical.
- In-sample best fixed sequence: a reference, reported but not a competitor. It can be deployed, but its score is optimistic because it is selected on the same replies; it is not a bound on adaptive policies.
- Learners: pooled and per-format, Beta(1.5, 0.5), choose among unused formats by `E[success] × gain(S) − cost`, 2,000 random orders of the held-out needs (seed 20261203). Per-need cost is the mean over orders.
- **Primary endpoint:** cost under the **reader**. Paired bootstrap over needs (10,000 resamples, seed 20261203), percentile 95% interval. Order variability is not independent data and is not used for inference.

## Hypotheses (decided now; results are reported whatever they are)
- H1: the per-format learner costs less than the pooled learner (reader, vague personas).
- H2: the per-format learner costs less than the dev-selected fixed sequence (reader, vague personas).
- H3: for the vague personas, the share of needs whose open replies are informative to the reader is at least one half.
- Descriptive: parser acceptance by format, informativeness by format, mean candidate-set size.
A hypothesis counts as supported for a (backbone, persona) cell only if the paired mean difference is negative and the interval excludes zero. With 12 needs and 4 cells per hypothesis, a null is the expected outcome; nothing will be called a win otherwise.

## Budget and stopping
Codex (gpt-6-luna): simulator at most 120 calls, reader at most 130 calls. DeepSeek: simulator at most 120, reader at most 130 (+ retries). If the Codex plan limit is hit, the stage stops and resumes from cache; no other model is substituted for a stage silently. All counts go to `llm_budget.md`.

## Known weaknesses (stated in advance)
Simulated users only; 12 needs and one draw per cell; two backbones; the reader is a single model per family and is validated only by whether the gold option stays in its list; the cross-family design confounds judge with backbone; the development set for `vague_recog` on gpt-6-luna is the `vague` data.

## Deviation 1 (2026-12-02, before any held-out result was computed)
The declared reader limits for deepseek-flash (1,500 tokens, retry at 4,000) returned empty text on the first items judged (backup need: 3 of the first 4 replies), because the model spent all of them on reasoning. This is an implementation limit and not the prompt. No held-out cost, informativeness or hypothesis result had been computed. Change: first attempt 12,000 tokens, retry 16,000 (`scripts/judge_heldout.py`). The partial run (4 rows, 3 empties) is kept in `experiments/format_heldout/discarded/`. The prompt, readers, policies, endpoint and hypotheses are unchanged. The new hash of `scripts/judge_heldout.py` replaces the old one in `heldout_manifest.json`; the original is kept as `judge_heldout_original`. Only the deepseek-flash reader (judging gpt-6-luna replies) is affected; the gpt-6-luna reader (judging deepseek replies) finished under the declared settings with 0 empties.
