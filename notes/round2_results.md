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
