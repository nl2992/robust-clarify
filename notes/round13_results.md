# Round 13 (CPU, synthetic channels, OpenDomainQA): why the penalty's ask-to-stop flips help

Script `scripts/precheck_round13.py`. Frozen penalty 0.02, k=min(2,#facets), 2 draws per record (3,407 records), numbers per 1,000 draws. "Over-ask" = plug-in asks although the true ask risk exceeds the true stop risk. Control: n=None uses the exact channel as the forecast (no sampling error, no misspecification).

| profile | n | plug-in asks | over-asks | flips | avoided harmful (gain) | suppressed beneficial (loss) | net | mean est. ask advantage of flipped asks | mean true advantage |
|---|---|---|---|---|---|---|---|---|---|
| truthful | 10 | 977 | 0 | 10.6 | 0 | 10.6 (0.12) | -0.12 | +0.011 | +0.011 |
| truthful | 50 | 975 | 0 | 8.8 | 0 | 8.8 (0.09) | -0.09 | +0.010 | +0.010 |
| p70_20 | 10 | 522 | 516 | 94.8 | 93.9 (3.74) | 0.9 (0.02) | +3.72 | +0.011 | -0.039 |
| p70_20 | 50 | 342 | 333 | 163.3 | 159.5 (4.28) | 3.8 (0.06) | +4.22 | +0.009 | -0.026 |
| p70_20 | exact | 10 | 0 | 5.3 | 0 | 5.3 (0.04) | -0.04 | +0.008 | +0.008 |
| p50_30 | 10 | 87 | 87 | 31.8 | 31.8 (4.90) | 0 | +4.90 | +0.010 | -0.154 |
| p50_30 | 50 | 0.6 | 0.6 | 0.6 | 0.6 (0.04) | 0 | +0.04 | +0.009 | -0.070 |

Reading (this construction only):
- On the mistaken profiles almost all plug-in asks are over-asks (516 of 522 at p70_20, n=10), yet with the exact channel the plug-in asks only 10 times per 1,000 and over-asks never. With the exact channel zero over-asking is structurally expected. The excess is therefore attributed to finite-sample channel estimation in this construction (forecasts sample the same true channel, no extra misspecification); this does not separate estimator bias from variance.
- The flipped asks are marginal: the estimated advantage is about +0.010 (inside the (0, 0.02] band that the 0.02 penalty flips) while the true advantage is negative (-0.026 to -0.154). The penalty works because estimation error makes marginal asks look slightly beneficial; it is not detecting channel reliability.
- Flips remove 94 to 160 harmful asks per 1,000 draws and suppress 1 to 4 beneficial ones (gain 3.7 to 4.9 vs loss 0.02 to 0.06 per 1,000). On truthful channels it suppresses 9 to 11 beneficial asks, each worth +0.011, costing 0.09 to 0.12 per 1,000 (about 0.0001 as in round 12).
- Caveat: the mechanism is shown for these synthetic profiles with a fixed continuation map; it does not show that LLM replies behave this way, nor that few-sample uncertainty is the cause for other constructions.
