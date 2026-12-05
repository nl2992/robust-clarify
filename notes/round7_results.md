# Round 7 (CPU, synthetic): label-free reliability signal

Script: `scripts/precheck_round7.py` (round-5 pipeline with s_lf = mean(1 - max forecast-row probability), no labels; adds a confident_wrong mechanism, 0 truth, all mass on one wrong reply). Tuning on the DEV mixture as in round 5; k=2; n_train 10 | 50; test families only.

- Conditioned correction with s_lf: tuning selected a=0 (no correction) for both penalty and TV at both n_train. It is inert: 0.0000 change everywhere, power 0 at every margin. s_lf does not carry the reliability information that the label-identified mis_hat did.
- Frozen mixture-tuned penalty (lambda 0.02) vs plug-in, unseen channels: p70_20 -0.0034 | -0.0045; p50_30 -0.0036 | 0.0000; concentrated -0.0038 | -0.0045. Truthful harm <= +0.0002, erasure_25 harm <= +0.0004.
- Frozen mixture-tuned TV (m 0.1 | 0.25): p70_20 -0.0053 | -0.0063; concentrated -0.0069 | -0.0057; truthful harm +0.0004; erasure_25 +0.0005. Point estimates favour TV over the penalty by about 0.002 on the mistaken channels (interval not yet differenced); this reverses the "no advantage" reading for this label-free, frozen setting.
- confident_wrong: oracle headroom 0.0000 (the forecast equals the true channel), so nothing to correct.
- Oracle headroom: -0.0156 | -0.0083 (p70_20). The frozen controllers close 22-55% (n=10) and 54-76% (n=50) of it.

Reading: with a label-free signal the reliability-conditioned correction is not supported in this simulator. A frozen mixture-tuned correction is supported, small, and TV may be slightly better than a constant penalty. Pilot v3 should make "frozen tuned penalty vs frozen tuned TV vs plug-in" primary and demote conditioning to a hypothesis to be tested only if dev data show s_hat tracks mistake rate. Needs paired CI for TV minus penalty before any claim.
