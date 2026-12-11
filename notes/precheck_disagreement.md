# CPU pre-check: do the controllers disagree, and is there headroom? (2026-12-03)

Script: `scripts/precheck_disagreement.py`. No model calls. SYNTHETIC STRESS TEST, not evidence about users.
Data: RegretBench ProductRecommendation (pinned b2978e1), CONTROLLED MODIFICATION (2-4 public intents, one
representative action per intent, exact 0/1 loss, defer 0.25, question cost 0.05, <=3 facets). 289 of 377 records
buildable (75 have 4 facets, 13 facets do not identify the intent). Prior: Dirichlet(2) per task. Khat = empirical
frequencies from n_train simulated replies per (intent, question) row; shared fixed mu from a (0.8, 0) reference.
Radii: eps = m / sqrt(n_train). 8 prior draws per task. dLoss = realized loss minus raw plug-in, under the TRUE channel
(negative = better).

## Result (n_train = 10, then 50)
| profile | oracle dLoss (n=10 / 50) | robust m=0.25 dLoss | robust m=0.5 dLoss | scalar dLoss | shrunk plug-in dLoss |
|---|---|---|---|---|---|
| truthful | 0 / 0 | +0.003 / +0.001 | +0.017 / +0.002 | 0 | 0 |
| erasure 25% | -0.0001 / 0 | +0.006 / +0.001 | +0.079 / +0.004 | 0 | 0 |
| erasure 50% | -0.0007 / 0 | +0.026 / +0.001 | +0.059 / +0.018 | 0 | 0 |
| mixed (erasure .2, mistaken .2) | -0.0205 / -0.0061 | -0.0165 / -0.0055 | -0.0201 / -0.0060 | 0 | 0 |

Ask rates in the mixed profile: plug-in 37% (n=10) and 13% (n=50); oracle 1.3% and 0.9%; robust m=0.5 0.5% and 0.1%.

## What this says
1. The controllers do disagree (robust vs plug-in: 3% to 90% depending on radius), so a pilot would not be uninformative on that axis.
2. Scalar reliability correction and a shrunk plug-in track the raw plug-in almost exactly (disagreement 0% to 9%). The plug-in
   is not fixed by shrinkage, because its error here is selection bias: choosing the best of noisy risk estimates favours asking.
3. A benefit appears ONLY where replies are mistaken (mixed profile). Under pure erasure, no controller beats the plug-in
   (oracle gain <= 0.0007), and robust at radii that matter makes things worse (up to +0.079).
4. HEADROOM IS SMALL: even the true-channel oracle improves on the plug-in by only 0.0205 (n=10) and 0.0061 (n=50).
   The proposed absolute gate of 0.02 is at or above the oracle's ceiling in every cell. As written, the primary gate
   cannot be met except at n_train=10 in the mixed profile, at the ceiling.
5. Large radii (m>=1, i.e. eps >= 1/sqrt(n)) stop asking almost entirely and cost +0.165 on truthful replies: that is generic
   conservatism, and fails the truthful noninferiority gate by a wide margin.

## Caveats
Plug-in here is empirical with no pooling across questions; a stronger calibrated plug-in (pooled by question type) could
shrink the mixed-profile gap further. The prior is uniform-ish; real beliefs come from an LLM and are miscalibrated.
Radii were not tuned on a dev split (this is a pre-check, not the pilot). Results use the true label structure for K.

## Consequences for the protocol (proposed, not yet frozen)
- Replace the absolute 0.02 gate with a headroom-relative criterion: fraction of the plug-in-to-oracle gap closed, plus an
  absolute floor chosen from the discovery data.
- Treat the mistaken-reply profile as the main stressor; erasure-only profiles are expected nulls and should be reported as such.
- Prefer RegretBench ProductRecommendation as the controlled benchmark: 289 buildable records versus a heuristic cut and
  invented action menus on ClarifyBench (kept as the native external check).
