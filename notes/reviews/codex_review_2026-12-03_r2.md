The round-2 results justify dropping the TV superiority claim. They support a narrower empirical observation, but the proposed causal characterization still overstates what has been established. Current readiness: **4/10**—substantially better discipline, insufficient evidence for the replacement contribution.

**1. Interpretation and remaining confounds**

“TV and scalar correction perform similarly” is supported; “equal the oracle” requires an equivalence margin and paired confidence intervals. Similar point estimates are insufficient. Likewise, heterogeneous settings are **uninformative about superiority**, rather than evidence that heterogeneity generally offers little headroom.

The largest overclaim is “boundary noise rather than model misspecification.” A correctly specified pooled estimator can still have finite-sample error. Its failure does not isolate the mechanism. Moreover, shared, potentially incorrect μ introduces downstream misspecification even when the reply-channel family is correct. Your oracle measures headroom **conditional on that continuation map**, which may suppress differences between questions.

Other concerns:

- Distinguish fixed-question threshold noise from selection optimism across questions. The k=1 result establishes that selection is unnecessary; it does not quantify either mechanism.
- The +0.16 truthful cost demonstrates failed transfer of mixed-channel tuning. It does not establish an unavoidable robustness–truthfulness tradeoff.
- Per-condition tuning gives methods access to the evaluation regime. That is reasonable for a controlled comparison, but more favorable than deployment with unknown reliability.
- Two draws per task provide weak coverage of estimation randomness. Family bootstrap intervals need to reflect dependence from reused tasks and channel draws; test-only bootstrapping also omits tuning variability.
- Intent priors, representative-action restrictions, clarification costs, and defer loss determine boundary density. The observed phenomenon may largely reflect this construction.
- Grid extension is acceptable if driven exclusively by dev results. Test-informed extension compromises the holdout.

**2. Is the re-scoping publishable?**

As presently stated, it is too thin for a strong ACL analysis paper. Noisy estimates plus threshold decisions producing avoidable errors is familiar. The contribution needs a language-specific, reproducible finding about when estimated clarification value fails—and a useful calibration rule that transfers.

The single most valuable experiment is a **paired, held-out LLM channel-estimation experiment**: compare raw plug-in with one frozen scalar correction, using an independent reference reply distribution to evaluate decisions. Include TV secondarily. This could establish whether realistic systematic estimation errors create a consequential failure and whether cheap calibration fixes it. Negligible plug-in regret or failed correction transfer would sharply lower the paper’s value.

**3. Redesign the pilot; do not skip it**

Make it a falsification study, not another TV competition.

- **Primary contrast:** scalar correction versus raw plug-in on held-out expected decision loss; pair all methods on identical cases and estimates.
- **Calibration:** choose one deployment-relevant dev mixture and freeze its parameter. Specify truthful noninferiority as a constraint with a justified margin.
- **Strata:** predefine truthful/mistaken replies, boundary proximity, and question/row reliability variation. Construct strata without examining method gains on test.
- **Reference:** separate channel estimation from evaluation replies. Define whose reply behavior constitutes the target channel. Label the oracle conditional on fixed μ.
- **Gates:** first establish meaningful oracle headroom; then test improvement and truthful noninferiority. Little headroom means the benchmark cannot adjudicate the claim.
- **Ledger:** allocate all 2,160 calls in advance across development, estimation, independent evaluation, and repeats; record model, prompt, seed, case, split, role, failures, and retries.

Thirty-six cases can validate feasibility and variance estimates; repeated calls cannot manufacture independent case coverage.

**4. What reaches 8/10?**

A frozen protocol, independently evaluated channels, meaningful headroom, transferable calibration, truthful-performance control, and appropriately narrow claims. Local 1.7B–3B models can support that standard for a small-model study. They cannot alone justify general claims about deployed LLM clarification systems.

SCORE: 4/10