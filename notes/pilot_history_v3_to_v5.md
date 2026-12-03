# History: pilot v1 to v5 amendments (superseded by notes/pilot_v5_protocol.md)

# Pilot v3 protocol (single specification; supersedes pilot_v2_protocol.md). Status: draft, not frozen, no LLM calls made.

## Claim (bounded)
Analysis study in one controlled adapter (RegretBench ProductRecommendation, public intents, representative actions): when the agent's forecast of user replies is wrong, plug-in ask/stop decisions over-ask or under-ask. We test whether a one-parameter, reliability-conditioned penalty reduces that loss. Not a claim about deployed clarification systems. TV sets: no material advantage observed.

## Estimand
Per-family paired difference in exact expected loss under the evaluator channel (fixed continuation mu): D = L(plugin) - L(penalty), averaged over families (equal weight), then over models (equal weight; per-model results also reported). Oracle conditional on the same mu.

## Label-free reliability signal (the r4 defect)
The synthetic mis_hat used identifiable mistaken replies, which an LLM pipeline cannot observe. v3 defines s_hat from forecast outputs only: for each family, sample the model's reply forecast m=5 times under paraphrased prompts; s_hat = mean over rows of (1 - modal-reply agreement), plus forecast mass on replies that contradict the stated intent. No evaluator labels, no true channel, no correction access to truth. Dev-family gate: Spearman(s_hat, evaluator-side mistaken rate) >= 0.5 with family-bootstrap lower bound > 0.2. If the gate fails, the conditioned correction is dropped and only the frozen penalty is reported (known to harm on erasure under systematic bias, see round6).

## Data roles (no reuse across roles)
- Dev LLM families (separate from the 36): calibrate s_hat -> penalty map (a, tau), audit forecast and continuation outputs by hand (20 items), estimate family-level variance. Cap 432 calls.
- Test families (36, untouched until freeze): evaluation only. Exploratory transfer study; confirmation needs fresh families.
- Synthetic stress channels (unseen rates, independently generated mechanism) evaluated with fixed parameters.

## Gates, margins, multiplicity (all in loss units)
1. Headroom: plug-in loss minus oracle loss >= 0.005 (loss is minimized) on test families, else report "inconclusive for this benchmark".
2. Primary: conditioned penalty vs plug-in, paired family bootstrap lower 95% bound > 0.005 benefit.
3. Truthful and erasure noninferiority: upper 95% bound on harm <= 0.005.
4. Round-6 stress rule: if synthetic systematic bias sigma=0.1 gives truthful harm > 0.005, claim is restricted to channels where forecast bias is below the calibrated level.
Primary contrasts: 1 (conditioned vs plug-in); secondary: conditioned vs frozen penalty, TV vs penalty (equivalence margin 0.002, reported as intervals). Holm over secondaries. "Underpowered" is a valid outcome. Power is never classified retrospectively.

## Power
Round 6 power at the actual primary margin (benefit lower bound > 0.005, 36 families): 0.20 (sigma 0), 0.04 (0.05), 0.00 (>=0.1); at 0.003 it was 0.79, 0.50, 0.001. Monte Carlo SE about 0.01 (1,500 draws). At 0.005 the primary test is expected to be underpowered at 36 families, so the run is designated feasibility/variance unless dev data show benefit >= 0.008.
Round 5 (multinomial noise only) is an upper bound. Round 6 shows power near 0 at sigma>=0.1. Before test calls, simulate with dev-estimated bias variance; if power < 0.5 at 36 families, run as feasibility/variance study only.

## Ledger and parsing
2,160 calls planned (cap 2,500), allocated dev 432 / estimation / evaluation / repeats; every call logged with model, prompt hash, seed, case, split, role, retries, failure. Deterministic JSON parsing; missing or malformed output counts as failure (uniform defer 0.25). Continuation prompts see no evaluator labels or reference channel. Model revisions frozen before the first call; user confirms any API use.

## Added after Codex r5 (7/10)
- s_hat ablation on dev: disagreement alone, contradiction alone, both. Disagreement misses confidently wrong forecasts; dev must include such cases. Contradiction rule: fixed string/intent-set match, specified before dev calls.
- Spearman gate establishes ranking only; usefulness requires the dev-fitted penalty to beat a dev-calibrated constant penalty on dev held-out folds. Dev family count: 12, 4-fold family CV for estimator selection, map fitting and gate; no reuse.
- Eligibility ('bias below calibrated level') needs a deployment-observable rule; evaluator-measured bias only defines a retrospective subgroup. Frozen-only fallback is descriptive, not inferential.
- Fixed-mu comparisons give intervention effects only; they do not identify selection optimism as the cause. A rigorous negative result is an acceptable outcome.
- Round 6 correction: at sigma 0.1 truthful harm +0.0058 [0.0025,0.0091] exceeds 0.005 only by point estimate; erasure +0.0041 is below it. Neither establishes failure of noninferiority; intervals straddle 0.005.

## v3.1 (after r5; specifications Codex asked for)
- **Primary channel/profile:** the LLM-forecast channel evaluated against the evaluator reply channel of the same model family (no synthetic corruption in the primary test). Synthetic profiles (.7,.2), (.5,.3), erasure_25, truthful are stress tests with fixed parameters, reported separately.
- **Tuning objective:** minimize mean exact expected loss on dev folds subject to truthful dev harm <= 0.0025; grid a in {0,.5,1,2}, tau in {0,.05,.1,.2}. Constant-penalty baseline gets the same grid and folds (lambda in {0,.01,.02,.04}).
- **Contradiction detector (fixed before dev calls):** a forecast reply contradicts a public intent if its normalized value is outside the intent's predeclared reply set from the adapter's `norm_prompt`. Forecast sampling: m=5, temperature 0.7, 5 fixed paraphrase templates, seed per (family, template).
- **Penalty map uncertainty:** family-level bootstrap (B=1000) of (a, tau) selection, reported with the dev CV loss.
- **Fallback status:** if the s_hat gate fails, the frozen constant penalty is descriptive only; no inferential claim.
- **Confidently-wrong stress (CPU, to run before dev calls):** forecasts with zero disagreement but a fixed wrong reply for a fraction f of rows; s_hat = 0 by construction. Expected: conditioned correction reduces to plug-in (no harm, no benefit); report this as a stated limitation.
- **Monte Carlo SE** for every power figure (binomial, 1,500 draws: <= 0.013).
- Round 6 numbers are stress-test evidence, not estimates for LLM behavior.

## v3.2 (after r6 = 7/10)
- **Executable rule:** `src/rclarify/reliability.py`. s_hat = 0.5*mean(1 - modal agreement) + 0.5*mean(share outside the intent's valid reply set); g = clip(a*max(0, s_hat - tau), 0, 0.5); g = 0 for s_hat <= tau, so the decision equals plug-in there. Tested in `tests/test_reliability.py`.
- **Correction to v3.1:** confidently-wrong forecasts that are valid and unanimous give s_hat = 0 and zero penalty (tested). The round-5/6 synthetic `mis_hat` used label-identified wrong mass and is NOT this signal; round 5/6 results are upper-bound stress evidence for a correction with privileged reliability. The LLM claim rests on s_hat, which no data yet validate.
- **Nested family CV (12 dev families, 4 outer folds of 3):** inner 3-fold on the other 9 families picks (w_dis, a, tau) and the constant lambda; the outer fold scores both; the gate (Spearman, benefit over tuned constant) uses only outer-fold predictions. Report outer-fold variance.
- **Eligibility:** no deployment rule is claimed. Conclusions are restricted to the evaluated model/profile conditions; evaluator-measured bias defines retrospective subgroups only.
- **Power:** pre-test simulation resamples dev-estimated family variance and re-runs tuning inside each draw; the 0.008 dev-benefit condition is necessary, not sufficient.
- **Contribution if no LLM data arrive:** a simulation/decision analysis of when plug-in ask-or-stop fails and where a calibrated penalty helps or harms, with the boundaries from rounds 3 to 6 and the label-free signal as a stated, untested requirement.

## v4 (after r7 = 7/10 and rounds 7-8): supersedes the conditioned primary
- **Primary contrast:** frozen dev-mixture-tuned TV (radius tuned per effective sample size) vs plug-in, then vs frozen tuned constant penalty (secondary, paired CI). Conditioning on s_hat is demoted to an exploratory hypothesis, tested only if dev shows s_hat tracks mistake rate.
- **Replaced statements:** "TV no advantage" holds for conditioned controllers; for frozen controllers round 8 shows TV beats the penalty by about 0.002 when its radius matches n (see notes/round8_results.md). The frozen-only fallback is a prospective inferential analysis if parameters are fixed before testing on untouched families.
- **Margins:** benefit margin 0.003 (0.005 unattainable: power <= 0.09 for every frozen controller); harm margin 0.005 on truthful and erasure. If power at 36 families is < 0.5 after dev-variance simulation, designate feasibility.
- **Claim:** with a fixed continuation, dev-mixture-tuned penalty and TV corrections reduce plug-in expected loss on some evaluated synthetic channel profiles; TV may add about 0.002 over a constant penalty only with matched radius. Benefits and harms depend on forecast misspecification.
- **Multiplicity:** primary = matched TV vs plug-in on p70_20-type channels; secondaries (TV vs penalty; penalty vs plug-in; truthful and erasure noninferiority) Holm-adjusted, 4 comparisons.
- **Stress to add:** confidently wrong channel forecasts with positive headroom and zero observable signal (r7: confident_wrong had zero headroom, vacuous).

- **Round 9 stress done (v4.1):** confidently wrong forecasts leave 0.04 to 0.16 of headroom that no frozen correction recovers (notes/round9_results.md). Claim boundary: corrections help under noisy or mildly misspecified forecasts only.

## v4.2 (after r8 = 7/10): corrections
- Power statement corrected: matched-TV point estimates on p70_20 exceed 0.005 at n=10 (-0.0069) and n=50 (-0.0058). The round-8 power numbers are a conditional sensitivity analysis (family resampling of observed effects, t-intervals, no retuning, no Holm), not a detectability limit. The 0.003 margin is justified by decision relevance only: it is about 2% of the always-defer loss 0.25 scale and 40% of a typical oracle headroom on mistaken channels; it was chosen after inspecting results.
- Status: the rounds 5-10 analysis is an EXPLORATORY finite-adapter study. Families are shared across rounds, no fresh holdout exists, and all configurations are disclosed (round 10 full map). Holm applies only to the stated four comparisons and does not cover earlier choices.
- Mechanism (round 10): all gains come from ask-to-stop flips; TV flips more over-asks than a constant penalty; radius mismatch flips valuable asks and reverses the advantage. TV vs penalty must be compared at equal truthful harm (frontier), not at their separately tuned points.

## v4.3 (round 11)
- Round 8's TV-over-penalty gain of about 0.002 was a frontier-position artifact: at equal dev-picked truthful/erasure harm, |TV - penalty| <= 0.0009 with sign depending on budget (notes/round11_results.md). TV vs penalty is therefore a secondary, equal-harm comparison with expected null; primary stays frozen correction (either family) vs plug-in. Wording: no consistent TV advantage over a constant penalty observed.

## v5 (after r9 = 7/10): single frozen primary and wording
- **Primary controller (frozen):** constant penalty lambda=0.02 on ask risk vs plug-in. TV (m=0.1 at n=10, 0.25 at n=50) is secondary, compared at equal truthful/erasure harm, not at separately tuned points.
- **Fresh-family check done (round 12):** one frozen evaluation on OpenDomainQA (3,407 families) with independent mechanism hetero_random. Penalty benefit replicated; achieved harms reported next to gains (notes/round12_results.md).
- **Wording:** conditioning on a reliability signal remains unvalidated (the label-free proxy s_lf was uninformative in this simulator; the LLM-observable s_hat is untested). The confident-wrong failure is shown for the tested forecasts (deterministic wrong value; forecast overstating reliability) only. In round 10 all observed loss changes were ask-to-stop flips. TV vs penalty: no consistent advantage at equal harm (round 11); equivalence is not established.
- **Decision principle to state:** a small constant increase on estimated ask risk removes asks whose value depends on trusting a reply channel estimated from few samples; it helps when true replies are less reliable than the forecast, costs <= 0.0002 when replies are truthful, and cannot help when the forecast is confidently wrong.
