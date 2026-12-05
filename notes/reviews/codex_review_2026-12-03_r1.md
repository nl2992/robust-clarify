The pre-check is sound as a controlled decision-level sanity check. It does **not yet support the method claim**. Its clearest finding is that conservative penalties can suppress harmful asking under one synthetic noise model, while causing substantial harm elsewhere.

**A. Design and interpretation**

The TV maximization code is correct for the stated row-wise TV balls and fixed continuation map. Rectangularity justifies maximizing each intent row separately. The true-channel oracle provides a valid ceiling **within that fixed policy class**.

The main limitations cut both ways:

- **Khat:** Independent empirical rows discard strong structure. Your generating channels share a low-dimensional `(rho, mislead)` model; an estimator pooling across intents and questions could recover them much more accurately. This favors robust over the current plug-in. Conversely, correctly specified, independent multinomial sampling excludes systematic prediction errors where robustness might help more.
- **Shared mu:** This cleanly isolates question selection, but the reference channel assumes no mistaken replies. Robust may primarily compensate for a continuation policy poorly suited to mistakes. Report sensitivity to several shared continuation maps. The oracle ceiling is conditional on mu.
- **Prior:** Dirichlet(2) supplies moderately diffuse, correct beliefs. It neither establishes behavior under concentrated beliefs nor tests belief misspecification. Concentrated beliefs change the value of deferral and asking substantially.
- **Radius:** `m/sqrt(n)` is a heuristic, not an established confidence radius. Coverage depends on reply alphabet size and simultaneous estimation across rows/questions. Broad, row-wise adversarial perturbations may impose implausible costs; post hoc radius selection could make robust look artificially good.
- **Same prior:** Using b for estimation-dependent pooling, decisions, and exact risk evaluation is appropriate for a conditional experiment. It becomes optimistic if you tune corrections on those same evaluated draws. Population generalization requires held-out tasks.
- **Winner’s curse:** Selecting the minimum noisy ask-risk estimate can create optimism, but the reported outcomes do not establish that mechanism. Fixed-question threshold crossings can also cause harmful asking. Failed shrinkage does not prove selection bias.

Also, “realized loss” here appears to mean **exact expected loss under the true channel**, not sampled realized outcomes.

**B. Gate and claim**

A headroom-relative metric is useful descriptively, but insufficient as the primary success gate. Ratios become unstable near zero headroom, and replacing a failed absolute target after inspection needs explicit discovery/confirmation separation.

Use held-out absolute improvement against the strongest calibrated plug-in, uncertainty intervals, and a prespecified truthful noninferiority margin. Report oracle-gap closure secondarily where headroom is meaningful.

The primary contrast should be **question-dependent channel uncertainty versus a tuned scalar risk correction with the same estimation information and validation budget**. Your current “scalar” baseline projects the channel into a restricted family; it does not adequately test generic risk correction.

For now, scope the project as an investigation of finite-sample failures in ask-or-stop control. Even the selection-bias diagnosis remains to be established.

**C. Baseline and decisive cheap experiment**

Add a correctly specified, pooled channel estimator: estimate shared `(rho, mislead)` across rows and questions, then compute ordinary plug-in VoI with the same mu. Include validation-based calibration.

Add a direct scalar penalty: ask-risk plus a tuned constant, and optionally a standard-error penalty.

Run a factorial CPU experiment varying question count, sample size, and homogeneous versus heterogeneous channel errors. Include a single-question condition, tune every method on separate tasks, and evaluate on held-out tasks.

If gains grow with question count and a scalar penalty matches TV robustness, the evidence supports generic optimism correction. To support your method, TV must outperform that correction where **which replies are wrong**, rather than overall reliability, matters.

**D. Benchmark**

RegretBench is reasonable for the controlled primary experiment, provided the transformation defines the scope prominently. It cannot establish realistic clarification performance alone.

The most serious threat is **privileged latent structure**: public intents, representative actions, and label-aligned channel construction give the controller information unavailable in deployment. Representative actions also remove within-intent utility variation. Explain who supplies every quantity at test time. The excluded 88 records further restrict generalization.

The ClarifyBench-I correction is justified by the supplied definition.

**E. Next three actions**

1. Run the pooled plug-in and tuned scalar-penalty comparison.
2. Test whether gains require multiple-question selection and genuine channel heterogeneity; vary shared mu.
3. Freeze a held-out protocol, then run a small LLM pilot measuring actual channel-estimation errors.

Stop pursuing the method claim if pooled estimation or scalar correction matches TV on held-out heterogeneous cases, or useful gains consistently violate truthful noninferiority.

Current readiness is **3/10**: useful negative evidence and improving scope, but the central baseline and mechanism tests are missing.

SCORE: 3/10