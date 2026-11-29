# Figure and writing plan (2026-11-29)

Conventions: `CLAUDE.md` (figures4papers style and academic-humanizer). Scripts live in `paper/figures/`.

| # | figure | type | content | model in figures4papers |
|---|---|---|---|---|
| 1 | `fig_teaser` | schematic, 3 panels | (a) the problem: a user replies "not sure" and nominal VoI keeps asking (dialogue bubbles, cost meter); (b) what current methods do: nominal VoI over-asks, max-min robust never asks; (c) RA-VoI: a belief gauge E[s] drops below τ after one non-answer and the agent gives a conditional answer | VIGIL teaser (grey dashed → grey → blue headers) |
| 2 | `fig_method` | schematic | reply → reader (answer / NULL / wrong) → belief Beta(a,b) × p(θ, η) → planner over ask / answer / conditional / abstain → execution → outcome feedback, shown as a dashed dark-red loop that updates (s, η) for the next session | ImmunoStruct and RNAGenScape schematics (pastel module boxes, block arrows, dashed feedback) |
| 3 | `fig_theory` | concept plot | E[s] = a/(a+b+k) after k non-answers vs τ: Corollary 1 flip and Proposition 2 count; inset with the over-asking bound c(1 − E[s]/s_nom) | Dispersion motivation (one emphasised callout) |
| 4 | `fig_overasking` | trend | cost vs true answer rate: nominal vs oracle vs never-ask vs max-min | VIGIL post-training line plot |
| 5 | `fig_sessions` | trend, 3 panels | cost by session for TEST / cooperative / high-η users | MACL learning curves |
| 6 | `fig_ablation_horizon` | trend | cost vs question budget T: flat for RA-VoI, rising for nominal | VIGIL ablation |
| 7 | `fig_clarifybench` | grouped bars | questions per task and coverage, clean vs noisy user, four agents | ImmunoStruct bars |

Writing: rewrite the abstract and introduction of `paper/main.tex` under the academic-humanizer rules, keeping every number.
