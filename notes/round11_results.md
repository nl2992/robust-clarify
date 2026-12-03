# Round 11 (CPU, synthetic): equal-harm frontier, TV vs constant penalty

Script `scripts/precheck_round11.py`. For each harm budget h (max of dev truthful and erasure_25 harm), TV radius m and penalty lambda are each picked on DEV families (largest dev gain on p70_20 + p50_30), then evaluated on TEST families with paired family-bootstrap CIs (B=800). Grids: m in 0.05..0.75 (9 values), lambda in 0.0025..0.1 (11 values).

TV minus penalty on p70_20 (negative favours TV), per budget h = 0.0005 | 0.001 | 0.0025:
- n=10: -0.0009 [-0.0017,-0.0003] | -0.0000 [-0.0002,+0.0002] | +0.0005 [+0.0001,+0.0009]
- n=50: -0.0000 [-0.0000,+0.0000] | -0.0005 [-0.0009,-0.0001] | -0.0001 [-0.0003,+0.0000]
On p50_30 (n=10): -0.0005 | +0.0003 | +0.0005, all intervals touch 0. On truthful and erasure_25 the TV-penalty harm differences are at most 0.0004 in magnitude, intervals include 0 except none excluding.

Reading: at equal harm the TV-penalty gap is at most 0.0009 in magnitude and changes sign across budgets (n=10: TV better at h=0.0005, penalty better at h=0.0025). Round 8's 0.002 TV advantage came from comparing a tuned TV with a differently placed constant penalty on the harm frontier. Revised statement: no consistent TV advantage over a constant penalty at equal truthful/erasure harm in this simulator (|difference| <= 0.001, sign depends on budget). The earlier "no material advantage observed" wording is restored for the penalty comparison; both corrections beat plug-in on mistaken channels by 0.004 to 0.008 at harm <= 0.0025 (p70_20), and by about 0.006 to 0.011 on p50_30 at n=10 only.
