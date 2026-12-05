# Round 8 (CPU, synthetic): frozen controllers, paired CIs, power

Script `scripts/precheck_round8.py`. Frozen penalty 0.02, TV m=0.1 and m=0.25 (radius m/sqrt(n_train)), fresh RNG seed, test families shared with rounds 5-7 (not a new-family holdout). k=2, 4 draws per family, family bootstrap B=800. Differences are controller minus plug-in or TV minus penalty (negative = better).

Matched configurations (the m that dev tuning picked for that n_train): n=10 -> m=0.1; n=50 -> m=0.25.
| n_train | profile | penalty vs plug-in | matched TV vs plug-in | matched TV - penalty |
|---|---|---|---|---|
| 10 | p70_20 | -0.0048 [-0.0073,-0.0025] | -0.0069 [-0.0095,-0.0046] | -0.0021 [-0.0033,-0.0011] |
| 10 | truthful / erasure_25 harm | +0.0001 / +0.0003 | +0.0002 / +0.0004 | about +0.0001 / +0.0002 |
| 50 | p70_20 | -0.0038 [-0.0051,-0.0027] | -0.0058 [-0.0071,-0.0045] | -0.0019 [-0.0027,-0.0012] |
| 50 | truthful / erasure_25 harm | +0.0002 / +0.0001 | +0.0004 / +0.0006 | +0.0002 / +0.0005 |

Findings:
- TV is better than the tuned constant penalty by about 0.002 on the mistaken channel p70_20 when its radius matches n_train, with harm on truthful and erasure channels below 0.001 (intervals upper bounds <= 0.0010). So "no material advantage" from rounds 2-3 does not hold for a frozen, mixture-tuned TV against a frozen constant; it held for conditioned corrections. Effect size is small relative to the 0.005 margin.
- Mismatched radius fails: m=0.25 at n=10 gives truthful +0.0027 and erasure +0.0045; m=0.1 at n=50 gives only -0.0023 on p70_20 and TV minus penalty +0.0015 [+0.0007,+0.0025] (worse than the penalty). The radius must be tuned per effective sample size.
- Gains are channel specific: p90_05 and p40_40 show nothing or noise; p50_30 at n=50 about 0.
- Power (36 families, benefit lower bound above margin, truthful and erasure upper bound <= 0.005): at the 0.005 margin all frozen controllers have power <= 0.09. At 0.003 the matched TV has 0.48 (n=10) and 0.80 (n=50); the penalty 0.07.
- Therefore a 0.005 benefit margin is not attainable for any frozen controller in this simulator; the primary margin has to be restated (0.003) or the study declared feasibility-only.
