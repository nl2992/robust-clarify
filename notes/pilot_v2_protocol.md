# Pilot v2: falsification study of plug-in VoI with LLM-estimated channels (PROPOSED, not frozen)

Replaces the TV-versus-baselines competition in `configs/pilot_v1.yaml` after rounds 1-3 (Codex 3/10 then 4/10).
Status: draft for Codex round 3. No model calls authorised until frozen and the ledger below is initialised.

## Question
With channels forecast by a small LLM (systematic, not multinomial, errors), does the raw plug-in over-ask under a mistaken-reply
channel enough to matter, and does ONE frozen scalar stop-bias correction fix it without hurting truthful replies?
TV-robust is a secondary arm. Superiority of TV over the scalar correction is NOT a hypothesis (round 3: equivalent on CPU).

## Design
- Benchmark: RegretBench ProductRecommendation controlled adapter (public intents, one representative action per intent; 289 buildable
  records), grouped by normalised prompt; 36 families: 12 dev, 24 test, drawn with seed 20261203, stratified by facet count k in {1,2,3}.
  CONTROLLED MODIFICATION: who supplies what at test time -> intents/actions/questions are given publicly to every method; the LLM
  supplies b0(theta), forecasts K_q(y|theta), and the continuation map mu_q(y). Labels (truthful value per intent) stay evaluator-side.
- Backbones: 3 local families on the 4060 (candidates: Phi-4-mini, Qwen2.5-3B, SmolLM3-3B or Qwen3-1.7B); chosen after
  `scripts/score_local_models.py` (capped, 8 calls per model, no API).
- Target channel: the declared synthetic stress profile (mixed: erasure .2, mistaken .2), plus truthful for the noninferiority
  check. Evaluation uses exact expected loss under the target channel with cached LLM continuations (complete one-question bank).
  Estimation and evaluation are separate: the LLM forecast K_hat is data, the profile is the evaluator's reference.
- Arms (identical beliefs, questions, mu, stop actions): raw plug-in (primary baseline); plug-in + one scalar penalty lambda frozen
  from dev; TV-robust with m frozen from dev (secondary); oracle channel (diagnostic, conditional on the LLM mu).
- Gates, in order: (1) HEADROOM: oracle-vs-plug-in gain >= 0.005 on dev, else report "benchmark cannot adjudicate" and stop;
  (2) paired test, test families only, family-clustered: scalar correction vs raw plug-in, lower CI bound > 0; (3) truthful
  noninferiority: loss increase on truthful replies <= 0.01 (upper CI); (4) equivalence report (margin 0.002) TV vs scalar.
- Strata predeclared: facet count; boundary proximity (|ask risk - stop risk| under the dev-estimated channel, median split).
- 36 families validate feasibility and variance only; repeated calls and models do not add independent cases.

## Call ledger (hard cap 2,500; planned 2,160; every call tagged role/model/prompt hash/seed/case/split/retry)
| role | calls |
|---|---|
| initial belief, 36 cases x 3 models | 108 (36 dev + 72 test... per model: 12 dev + 24 test) |
| channel forecast, 3 questions | 324 |
| continuation, 4 replies | 1,296 |
| shared reply verbalization (language realization) | 432 |
| retries (infrastructure errors only) | <= 340 headroom |
Reply parsing: if parsing needs a model call it is NOT in 2,160; either use deterministic matching on the verbalizer's value tag
(then no call) or add a ledger line before freezing. Local inference only; paid APIs not authorised.

## Open before freeze
model revisions/quantisation/prompt hashes; parsing choice; the independent reply generator for E4; lambda/m grids set from dev only;
power from dev variance (does 24 test families detect the dev effect?); hand audit of 100 question-reply pairs.

## Revisions after Codex r3 (5/10) and round 4
- Transfer: freeze parameters on ONE dev profile, evaluate on unseen reliability levels and an independently generated channel. Round 4 shows a frozen
  scalar fails across reliability levels (truthful +0.157), so the primary correction becomes reliability-conditioned (lambda a function of the estimated
  pooled mistaken-reply rate), tuned on dev over a MIXTURE of profiles; the frozen scalar is kept only as a negative control.
- Estimand: per-model and pooled-over-models effects both reported; family is the unit; each family contributes exactly one record (first in sorted cig_id order);
  models weighted equally; primary = pooled paired difference to raw plug-in, family-clustered.
- Margins in loss units: benefit margin 0.01 (lower CI > 0.01 on test), truthful harm margin 0.005 (upper CI <= 0.005). The 0.005 dev headroom gate is a
  feasibility filter only; failure means INCONCLUSIVE for this benchmark. "Underpowered" is an allowed outcome, decided by a CPU power simulation over plausible
  effects and family correlations run before freezing.
- Parsing: deterministic matching on the verbalizer value tag; any unparsable or empty output counts as a failure with loss 1 and is ledgered.

## Revisions after round 5 (power)
- The 0.01 benefit margin is dropped (power <= 3.4% at 48 families even when the true gain is 0.0106). New primary benefit margin: 0.005 absolute expected loss at the primary
  unseen channel, harm margin 0.005 on truthful and erasure-only channels, justified by the oracle gain (0.017 at (.7,.2), n_train=10).
- With 24 test families the CPU power is about 0.54 (n_train=10) and 0.08 (n_train=50); 36 test families 0.76 and 0.14. Plan: tune a, tau on a CPU dev mixture (no LLM calls)
  and use ALL 36 families as test, so the call ledger is unchanged; the LLM-specific part is then only the estimation noise. Report "underpowered" if the measured
  effective estimation error is closer to n_train=50 than n_train=10.
- The primary arm is the reliability-conditioned correction; TV is secondary and expected equivalent; the frozen scalar is a negative control.
