# Round 9 (CPU, synthetic): confidently-wrong forecasts with positive headroom

Script `scripts/precheck_round9.py`. Forecast Kh is a deterministic channel (zero disagreement, no contradiction); evaluator channel Kt differs. Frozen penalty 0.02 and TV (m 0.1, 0.25, n=50) see only Kh. Differences vs plug-in, family bootstrap B=600, test families.

- "wrong" forecast (every intent answered with one wrong value): oracle headroom -0.162 (truthful), -0.110 (erasure_25), -0.0005 (p70_20). Penalty and both TVs change nothing (+0.0000 everywhere).
- "partial" forecast (forecast says replies are perfectly truthful): headroom -0.0415 on p70_20; penalty -0.0012 [-0.0031,0.0000], TV m=0.25 -0.0015 [-0.0037,0.0000]; harm on truthful and erasure <= +0.0005.
- Reading: large headroom exists when forecasts are confidently wrong, and no frozen correction recovers it (at most 4% of the headroom). The corrections address estimation noise and mild misspecification, not confident forecast error. This is a stated limitation and a boundary of the claim; recovering such cases needs independent evidence about the user channel, which is outside this one-question controller.
