# Round 12 (CPU, synthetic channels): one frozen evaluation on fresh families

Script `scripts/precheck_round12.py`. Data: RegretBench OpenDomainQA test split (never used in rounds 1-11), loaded with the same adapter (`load` now skips records raising a schema ValueError, reason `invalid_schema`). 6,286 records: 3,407 buildable, 2,879 excluded (2,502 more than 3 facets, 252 invalid schema, 125 facets that do not identify the intent). Each buildable record is its own family (3,407). k = min(2, #facets), 4 draws per family.
Frozen before running (from ProductRecommendation dev tuning, round 11): constant penalty lambda=0.02 (primary); TV m=0.1 at n=10 and m=0.25 at n=50 (secondary). Independent mechanism: hetero_random (per-intent truthful probability U(0.4,1.0), remainder on one random wrong value). Differences are controller minus plug-in; negative = better. B=800 family bootstrap.

| n_train | profile | oracle | penalty | TV | TV - penalty |
|---|---|---|---|---|---|
| 10 | truthful (harm) | 0.0000 | +0.0001 | +0.0003 | +0.0002 |
| 10 | erasure_25 (harm) | -0.0002 | +0.0002 | +0.0005 | +0.0003 |
| 10 | p70_20 | -0.0168 | -0.0035 [-0.0038,-0.0033] | -0.0057 [-0.0060,-0.0054] | -0.0022 |
| 10 | p50_30 | -0.0129 | -0.0050 | -0.0070 | -0.0020 |
| 10 | hetero_random | -0.0124 | -0.0020 [-0.0023,-0.0016] | -0.0027 | -0.0007 |
| 50 | truthful (harm) | 0.0000 | +0.0001 | +0.0004 | +0.0002 |
| 50 | erasure_25 (harm) | 0.0000 | +0.0002 | +0.0006 | +0.0004 |
| 50 | p70_20 | -0.0088 | -0.0046 [-0.0048,-0.0044] | -0.0069 [-0.0071,-0.0066] | -0.0023 |
| 50 | p50_30 | -0.0001 | -0.0001 | -0.0001 | 0.0000 |
| 50 | hetero_random | -0.0023 | -0.0000 [-0.0001,+0.0001] | +0.0007 [+0.0005,+0.0009] | +0.0007 |

Readings:
- The frozen penalty reduces plug-in loss on mistaken channels on fresh families (p70_20: -0.0035 and -0.0046, about 21% and 52% of oracle headroom) with truthful and erasure harm at most +0.0002. This replicates the ProductRecommendation direction, with the same effect size, under a different task source and an independent mechanism.
- Penalty gain on hetero_random is smaller (-0.0020 at n=10, zero at n=50 where headroom is only 0.0023).
- Frozen TV gains an extra 0.002 on p70_20 and p50_30 but its harm on truthful and erasure is 2 to 3 times the penalty's (still <= +0.0006) and at n=50 it is worse than plug-in on hetero_random (+0.0007). The TV-over-penalty edge is again a trade on the harm frontier, not an equal-harm advantage (round 11); not a free improvement.
- Intervals are narrow because the 3,407 records are treated as independent families; their variance reflects intent priors and channel draws only, not between-domain variation. Report as an effect on this adapter's tasks, not a population estimate for clarification settings.
- All gains are below the oracle headroom; at n=50 on p50_30 and hetero_random there is almost nothing to recover.
