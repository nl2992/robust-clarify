# Held-out replication: results (2026-12-02), as declared in `heldout_declaration.md`

12 new needs, formats open / choice / binary pair, personas vague and vague_recog (plus a 4-need specified control), backbones gpt-6-luna and deepseek-flash as simulated users (112 calls each). Reader: cross-family (deepseek-flash reads luna replies; gpt-6-luna reads deepseek replies). Empties: 2 of 112 (deepseek reader), 0 of 112 (luna reader). Analysis `scripts/replay_heldout.py` (2,000 orders, paired bootstrap over the 12 needs). Raw outputs `experiments/format_heldout/results_<backbone>_<reader|parser>.csv`. **Deviation 1:** the deepseek reader's token limits were raised from 1,500/4,000 to 12,000/16,000 before any result existed (see declaration).

## Primary endpoint (reader), paired difference in cost per session (negative = first policy cheaper), 95% interval over needs
| replies from | persona | open informative (mean list size) | choice informative | H1: per-format − pooled | H2: per-format − dev-selected fixed |
|---|---|---|---|---|---|
| gpt-6-luna | vague | 10/12 (1.75) | 11/12 (1.33) | +0.06 [−0.31, +0.59] | −0.69 [−2.37, +0.31] |
| gpt-6-luna | recognition | 11/12 (1.67) | 11/11 (1.00) | −0.09 [−0.24, +0.08] | +0.16 [−0.19, +0.46] |
| deepseek-flash | vague | 8/12 (2.42) | 8/12 (2.42) | −0.15 [−0.80, +0.28] | +0.76 [−0.05, +1.99] |
| deepseek-flash | recognition | 8/12 (2.33) | 12/12 (1.00) | **−0.45 [−0.65, −0.25]** | +0.13 [+0.07, +0.20] |

- **H1 (declared rule: negative mean and interval excluding zero) met in 1 of 4 cells** (deepseek, recognition wording, unadjusted). The mean is negative in 3 of 4 cells; the other intervals include zero.
- **H2 (same rule) met in 0 of 4:** the negative mean in the first row has an interval that includes zero, and in the last row the development-selected fixed sequence is cheaper than the learner with an interval excluding zero.
- **H3 is descriptive only** (no inferential rule was declared; 8 of 12 against 0.5 gives p of about 0.19): open replies narrow the options for 8 to 11 of 12 needs under every cross-family reader.
- The one cell where the per-format learner has a lower cost with an interval excluding zero is also the one where open replies are less informative than multiple-choice replies (mean list size 2.33 against 1.00). This is an observation in one cell, not a general condition.

## Secondary (parser, strict)
Open replies accepted: 0/12 in three cells, 1/12 for luna with the recognition wording. Choice accepted: luna 7/12 and 11/12, deepseek 6/12 and 8/12. Binary pair accepted: luna 7/12 and 10/12, deepseek 0/12 and 4/12. Per-format − pooled (parser): luna vague +0.64 [−0.48, +1.58], luna recognition −0.56 [−0.80, −0.33], deepseek vague −0.23 [−0.50, +0.11], deepseek recognition −0.50 [−0.69, −0.27]. Per-format − dev-selected is positive in all four parser cells (worse), with intervals excluding zero in three.

## Reading
The development finding replicates: open replies are informative to a blind reader; the per-format learner had a lower mean than a pooled learner in 3 of 4 cells but an interval excluding zero in 1; and a fixed sequence picked on development needs was not reliably worse than the learner and was cheaper with an interval excluding zero in 1 cell (reader) and in 3 of 4 parser cells. With 12 needs, one draw per cell and two backbones, this remains a simulated-user result.

## Human-label sensitivity replay (post hoc, 2026-12-02)
labels_NL.csv (one labeller) replace the reader for held-out sets: all formats informative 12/12; per-format = pooled (0.00) in all 4 cells; per-format minus dev-selected fixed: luna plain +0.417 [0.167,0.667], luna recog +0.333 [0.083,0.583], ds plain -0.083 [-0.25,0.0], ds recog +0.417 [0.167,0.667]. Outputs: experiments/format_heldout/results_*_reader_human.csv. Not part of the frozen declaration.

## v2 replay (post hoc, scripts/replay_heldout_v2.py): rerun-learning bootstrap and graded (format-aware) learners
Outputs experiments/format_heldout/results_{codex,deepseek}_v2_{reader,human}.txt. Reader: per-format - pooled only ds recog excludes zero (-0.434 [-0.750,-0.083]). Human labels: per-format-frac - pooled-frac -0.312, -0.207, +0.094 (ds plain), -0.298 (intervals touch 0). Dev-fixed still cheaper than per-format-frac in 3 of 4 human cells.

## Human-label sensitivity, second labeller LL (2026-12-02, post hoc)
Labels_LL.csv: gold kept 218/224, controls 16/16, repeats 8/8, exact match with reader 122/224 (mean set 1.40), kept truth in all 7 reader exclusions. NL vs LL: exact 151/224, kappa 0.64, 66 of 73 disagreements nested; both keep truth 217/224. Replay with LL labels (results_*_reader_human_LL.csv, results_*_v2_human_LL.txt): per-format - pooled +0.087 [-0.250,+1.208], -0.080 [-0.333,0.000], +0.082 [-0.250,+1.458], +0.143 [-0.917,+1.708]; per-format - dev-fixed +0.174 [-0.083,+1.292], +0.081 [0.000,+0.167], +0.248 [0.000,+1.625], -0.248 [-1.751,+1.750]. NL outputs renamed *_human_NL. Disagreements not adjudicated (scripts/adjudicate_labels.py -> human_labels/disagreements.csv, 73 rows).
