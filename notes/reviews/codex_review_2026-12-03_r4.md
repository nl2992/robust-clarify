The evidence improves the diagnosis substantially. It does not yet validate the proposed LLM intervention.

**1. Round 4–5 conclusions**

- **Frozen scalar fails across reliability levels:** supported for the round-4 tuning rule and tested synthetic channels. Round 5 shows mixture tuning largely removes that failure, so this is not a general impossibility result for frozen corrections.
- **Conditioning transfers:** supported locally within this synthetic channel family. Nearby dev profiles, shared corruption construction, and an investigator-chosen hinge limit the extrapolation. Report uncertainty for conditioned-versus-frozen differences directly.
- **TV adds nothing:** say “no material advantage observed in these experiments.” Similar point estimates do not establish equivalence without sufficiently tight paired intervals.
- **Power depends on estimation noise:** plausible within the simulator. “Effective multinomial sample size” may poorly summarize systematic LLM errors: equal aggregate error can produce different ask/stop mistakes.

Fixed continuations, restricted representative actions, and synthetic corruption could reverse method rankings. The positive interaction establishes overlapping intervention effects in this setup; it does not independently identify selection optimism as the causal source.

**2. Contribution and largest defect**

An honest ACL analysis paper is possible if it establishes a reproducible failure mechanism, its practical frequency, and when correction helps or harms. Measuring an effective sample size alone is insufficient.

**The largest defect is the undefined deployment-observable reliability signal.** Synthetic `mis_hat` uses identifiable mistaken replies. With evaluator-side truth labels hidden, how does the LLM pipeline estimate that quantity? A self-forecast mistaken rate need not be calibrated to actual mistakes. If correction receives evaluator reliability or labeled errors unavailable to the baseline, the central result becomes privileged calibration. Resolve this before calls.

**3. CPU tuning and all 36 test families**

Acceptable for a strictly frozen, simulator-trained transfer experiment. It cannot substitute for LLM calibration evidence, and “the LLM-specific part is only estimation noise” is unjustified: beliefs, continuations, channel errors, and their correlations also change.

Require separate LLM development families to define and calibrate the observable reliability estimator, audit outputs, and estimate family-level variance. Keep evaluation families untouched. Alternatively, freeze everything synthetically and designate all 36 as an exploratory transfer study; reserve fresh families for confirmation. Do not classify power retrospectively from observed effect or an inferred sample-size proxy.

**4. What would earn 8/10**

**CPU-only:** consolidate the contradictory protocol into one specification; fix primary profile, benefit sign, margins, gates, tuning objective, and multiplicity handling. Validate power across systematic, correlated forecast errors and report simulation uncertainty. Separate mechanistic attribution from intervention effects.

**New LLM observations:** demonstrate a label-free reliability estimator; obtain separate calibration data; verify forecast and continuation failures manually; evaluate frozen corrections on untouched families and independently generated mistake mechanisms. Show paired benefit and truthful/erasure noninferiority with informative intervals, alongside strong calibrated frozen baselines.

Dropping the unattainable margin is reasonable, but oracle headroom alone does not justify the replacement’s practical importance. Current readiness remains limited by an unresolved measurement problem.

SCORE: 6/10