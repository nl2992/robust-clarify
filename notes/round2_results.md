# Round 2 CPU factorial: does TV uncertainty beat generic optimism corrections? (2026-12-03)

Script `scripts/precheck_round2.py`; SYNTHETIC, no model calls; RegretBench controlled adapter (289 buildable records,
tasks restricted to those with >= k facets). Dev/test split by family hash; every method's parameter (lambda in
{0..0.3}, TV multiplier m in {0.1..1.0}) tuned per condition on dev, evaluated on held-out test, 95% CIs clustered by
family (1000 bootstrap draws), 2 prior/estimate draws per task. dLoss = exact expected loss under the true channel minus
raw empirical plug-in (negative is better). Extra baselines: pooled_q (shared (rho, mislead) per question), a tuned
scalar penalty (ask-risk + lambda), robust around raw and pooled centres, true-channel oracle (fixed-mu ceiling).

## Findings (shared mu from a clean (0.8, 0) reference; n_train 10 | 50)
| channel | k | tuned penalty | tuned TV-robust | oracle | pooled_q |
|---|---|---|---|---|---|
| homogeneous (rho .6, mistaken .2) | 1 | -0.0122 \| -0.0040 | -0.0122 \| -0.0039 | -0.0124 \| -0.0043 | -0.0028 \| -0.0007 |
| | 2 | -0.0235 \| -0.0086 | -0.0235 \| -0.0090 | -0.0235 \| -0.0090 | -0.0061 \| -0.0021 |
| | 3 | -0.0211 \| -0.0107 | -0.0211 \| -0.0113 | -0.0214 \| -0.0113 | -0.0025 \| -0.0030 |
| question-dependent | 1-3 | -0.0009..+0.0006 | -0.0010..+0.0015 | -0.0052..-0.0000 | up to -0.0027 |
| row (which replies are wrong) | 1-3 | -0.0014..+0.0005 | -0.0015..+0.0005 | -0.0032..-0.0001 | +0.0028..+0.0058 (worse) |

1. A one-parameter stop-bias penalty equals tuned TV-robust, and both equal the oracle, in the homogeneous channel.
   The gain is generic conservatism: the controllers stop where the oracle stops. Pooling the correctly specified
   (rho, mislead) does NOT recover it (pooled_q closes about 20% of the gap), because estimation noise at the ask/stop
   boundary dominates; this also shows plug-in failure here is boundary noise, not model misspecification.
2. Where reliability varies by question or by (intent, question) row, the oracle itself gains at most 0.0052, and neither
   robust nor penalty beats the plug-in with CI excluding zero. Pooling makes the row channel worse (+0.003 to +0.006).
3. Truthful noninferiority fails at n=10: the parameters tuned on mixed replies cost +0.16 on truthful replies for
   both penalty and robust. At n=50 the cost is <= +0.007.
4. A mistaken shared continuation map (0.6, 0.2) shrinks every gain (oracle <= 0.0083); robust still ~ penalty.
5. Gains grow from k=1 to k=2 but k=1 already shows -0.0122, so question selection among several questions is not the
   source; the fixed-question threshold crossing is.

## Status of the method claim
Codex's own stop condition ("scalar correction matches TV on held-out heterogeneous cases") is met in the homogeneous
case and the heterogeneous cases have no headroom to separate the methods. Under this synthetic generator, the claim
"question-dependent TV uncertainty beats calibrated plug-in and scalar correction" is NOT supported. What survives is a
descriptive result: in ask-or-stop control with empirical channel estimates, the plug-in over-asks near the boundary
under mistaken replies and a simple stop-bias recovers the oracle; the open question is whether LLM-estimated channels
(which have systematic, not multinomial, errors) behave differently. That needs the LLM pilot, not more synthetic grids.
Caveats: grids hit tuned optimum interior only after extension; 2 draws per task; synthetic errors are independent
multinomial (Codex flagged this favours the plug-in); radius m/sqrt(n) is a heuristic.

## Corrections and round 3 (after Codex r2, 4/10)
Overclaims withdrawn: (a) "equal the oracle" needed an equivalence test; (b) the pooled estimator not recovering the gain does
not isolate "boundary noise rather than misspecification" (finite-sample error of the pooled estimator and a possibly wrong
shared mu remain); (c) heterogeneous cells are UNINFORMATIVE about superiority (no headroom under this construction), they do not
show heterogeneity generally has little headroom; (d) the +0.16 truthful cost shows tuning on a mixed channel does not transfer,
not an unavoidable tradeoff; (e) the grid extension was made after looking at test-and-dev output together, so the holdout was
not clean for that choice; round 3 reuses the extended grids but declares the margin first.

Round 3 (`scripts/precheck_round3.py`, margin delta = 0.002 declared before running, 6 draws per task, 95% family-clustered
paired CIs, homogeneous mistaken-reply channel, clean shared mu):
- tuned penalty vs tuned TV-robust: difference 0.0000 (CI within +-0.0003) in all six (n, k) cells -> EQUIVALENT within 0.002.
- tuned TV-robust vs oracle: +0.0001 to +0.0002 (upper CI <= 0.0007) -> EQUIVALENT within 0.002; the oracle gain over the
  plug-in ranges from -0.0030 (n=50, k=1) to -0.0281 (n=10, k=3).
- mechanism split: letting the TRUE channel make only the ask/stop call (plug-in picks the question) recovers the whole oracle gain
  in every cell; letting the true channel pick the question while the plug-in decides ask/stop recovers 0 at k=1 and about
  30-50% at k>=2 (e.g. -0.0086 of -0.0239 at n=10, k=2). So ask/stop threshold errors dominate and selection optimism is a secondary,
  separate contributor.
Still conditional on: fixed clean mu, 0/1 loss with defer 0.25, Dirichlet(2) beliefs, representative-action construction, independent
multinomial estimation noise.

## Round 4 (scripts/precheck_round4.py; Codex r3 = 5/10): transfer and full 2x2 mechanism
Tuned on DEV families under profile A (truthful .6, mistaken .2, null .2): lambda=0.2 and TV m=1.0 at both n_train (10, 50). Evaluated on TEST
families under channels never used for tuning (k=2, 6 draws per task, family-clustered 95% CIs, difference to raw plug-in, expected loss):
| channel | oracle gain (n=10 / 50) | frozen penalty (n=10 / 50) | frozen TV-robust (n=10 / 50) |
|---|---|---|---|
| A (tuning profile) | -0.0210 / -0.0065 | -0.0210 / -0.0063 | -0.0210 / -0.0063 |
| concentrated mistakes (same rates, systematic wrong value) | -0.0222 / -0.0072 | -0.0218 / -0.0067 | -0.0218 / -0.0067 |
| truthful | 0 / 0 | +0.1574 / +0.1624 | +0.1572 / +0.0138 |
| erasure 50% | -0.0002 / 0 | +0.0569 / +0.0584 | +0.0569 / +0.0584 |
| mild (.8, .1) | -0.0038 / -0.0007 | +0.0523 / +0.0546 | +0.0523 / +0.0540 |
| heavy (.4, .5) | -0.0007 / 0 | -0.0007 / 0 | -0.0007 / 0 |
Findings: (1) a frozen stop-bias or TV radius transfers across the mistake MECHANISM at matched reliability but fails across reliability LEVELS:
it harms truthful, erasure-only and mild channels by 0.014 to 0.162. Any deployable correction must be conditioned on estimated reliability, not
frozen. (2) Where reliability is heavy, headroom is about zero, so nothing can be shown. (3) 2x2 at n=10: stop-by-true alone -0.0210, selection-by-true alone
-0.0082, both -0.0210, interaction +0.0082 [+0.0060, +0.0103]; the effects overlap (not additive), so "selection optimism" is a partial, overlapping
contributor and the dominant intervention point is the ask/stop call. All still exploratory (grids were extended after test inspection) and synthetic.
Next CPU step suggested by this: a reliability-conditioned correction lambda = g(estimated pooled mislead rate), tuned on dev over a mixture of profiles,
evaluated on unseen profiles with the truthful constraint; plus a power simulation with family dependence.

## Round 5 (scripts/precheck_round5.py): reliability-conditioned correction, unseen profiles, family-dependent power
Correction lambda = a * max(0, mis_hat - tau) (or TV radius eps = same quantity), mis_hat = pooled mistaken-reply rate estimated from the same n_train
replies per row; tuned on DEV families over the profile MIXTURE {truthful, erasure 50%, (.6,.2), (.8,.1)}; evaluated on TEST families, k=2, 4 draws per task,
under profiles never used for tuning. Difference to raw plug-in (expected loss), family-clustered 95% CI; n_train = 10 | 50:
| unseen channel | oracle | frozen penalty | frozen TV | conditioned penalty | conditioned TV |
|---|---|---|---|---|---|
| truthful (constraint) | 0 \| 0 | +0.0001 \| 0.0000 | +0.0002 \| +0.0002 | 0 \| 0 | 0 \| 0 |
| (.7,.2) primary | -0.0174 \| -0.0082 | -0.0047 \| -0.0037 | -0.0066 \| -0.0054 | -0.0106 \| -0.0055 | -0.0107 \| -0.0056 |
| (.5,.3) | -0.0134 \| 0 | -0.0066 \| 0 | -0.0076 \| 0 | -0.0130 \| 0 | -0.0130 \| 0 |
| (.9,.05) | -0.0010 \| -0.0003 | +0.0008 \| 0 | +0.0008 \| +0.0003 | +0.0004 \| 0 | +0.0004 \| 0 |
| (.4,.4) | -0.0038 \| 0 | -0.0015 \| 0 | -0.0038 \| 0 | -0.0038 \| 0 | -0.0038 \| 0 |
| erasure 25% | 0 \| 0 | +0.0003 \| +0.0005 | +0.0008 \| +0.0010 | 0 \| 0 | 0 \| 0 |
| concentrated mistakes (.6,.2) | -0.0253 \| -0.0073 | -0.0061 \| -0.0045 | -0.0089 \| -0.0060 | -0.0144 \| -0.0050 | -0.0143 \| -0.0050 |
Findings: (1) tuning on a profile MIXTURE removes the truthful harm seen in round 4 (<= +0.0010 on every harm-risk channel). (2) Conditioning on the estimated
mistaken-reply rate recovers 61% of the oracle gap at (.7,.2) and essentially all of it at (.5,.3) at n=10, versus 27-38% for frozen corrections; at n=50
headroom shrinks and the conditioned correction recovers 67% at (.7,.2). (3) Conditioned penalty and conditioned TV are again indistinguishable (<= 0.0001 apart),
so the contribution is the reliability-conditioning, not the uncertainty set. (4) POWER: success needs benefit lower CI > margin AND truthful-harm upper CI <= 0.005
at the primary unseen channel (.7,.2). With margin 0.01 power is <= 3.4% at 48 families (n=10) and 0 (n=50): the 0.01 margin from protocol v2 is unreachable and
must go. With margin 0.005: n=10 -> 22% / 54% / 76% / 89% at 12 / 24 / 36 / 48 families; n=50 -> 6% / 8% / 14% / 13%. Margin 0.003: n=10 -> 47% / 85% / 97% / 100%;
n=50 -> 30% / 53% / 63% / 71%. So detectability depends mainly on how noisy the channel estimates are (effective n_train), which the LLM pilot must measure.
Caveats: synthetic; the dev mixture contains profiles near the unseen ones; hinge form g() chosen by me, not searched; family bootstrap uses 800 draws.
