# Round 6 (CPU, synthetic): systematic, family-correlated channel-estimation error

Script: `scripts/precheck_round6.py`. Output: `data/processed/precheck_round6.json` (gitignored).
Setup: Khat is the true channel shifted by a per-family bias beta ~ N(0, sigma), shared across rows and questions, plus multinomial noise (n_train=50).
Correction parameters are fixed from round 5 (a=1.0, tau=0.1; frozen penalty 0.02; frozen TV m=0.1). Test families only, 600 family bootstraps, k=2 questions.

| sigma | cond. penalty gain on (.7,.2) | truthful harm (cond. penalty) | erasure_25 harm | power, 36 families, benefit>0.003 |
|---|---|---|---|---|
| 0 | about -0.005 | about 0 | 0.0000 | 0.79 |
| 0.05 | -0.0055 | +0.0010 | 0.0000 | 0.50 |
| 0.10 | -0.0035 | +0.0058 | +0.0041 | 0.001 |
| 0.20 | -0.0016 | +0.0067 | +0.0052 | 0.000 |

Readings (all synthetic, one simulator):
- Under systematic bias of sigma >= 0.1 the reliability-conditioned correction has truthful harm +0.0058 [0.0025, 0.0091] (point estimate above, interval straddling the 0.005 margin) and erasure harm +0.0041, so noninferiority is not established, and its benefit on unseen channels shrinks.
- Power collapses with sigma. The multinomial-noise power curves of round 5 are an upper bound; "effective sample size" does not summarize systematic errors, as Codex r4 argued.
- Frozen penalty and frozen TV also harm on erasure at sigma >= 0.1 (+0.002 to +0.005). Conditioned penalty and conditioned TV remain indistinguishable. No material advantage of TV observed.
- The oracle headroom grows with sigma (up to -0.015 on truthful), so systematic error creates real plug-in regret; the tested correction does not recover it.
- Implication: before any LLM call the pilot must (1) define a label-free reliability estimator, (2) measure real forecast bias on separate dev families, (3) treat the outcome "correction fails under systematic error" as a reportable result.
