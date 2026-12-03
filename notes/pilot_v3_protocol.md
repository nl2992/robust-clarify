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
1. Headroom: oracle minus plug-in >= 0.005 on test families, else report "inconclusive for this benchmark".
2. Primary: conditioned penalty vs plug-in, paired family bootstrap lower 95% bound > 0.005 benefit.
3. Truthful and erasure noninferiority: upper 95% bound on harm <= 0.005.
4. Round-6 stress rule: if synthetic systematic bias sigma=0.1 gives truthful harm > 0.005, claim is restricted to channels where forecast bias is below the calibrated level.
Primary contrasts: 1 (conditioned vs plug-in); secondary: conditioned vs frozen penalty, TV vs penalty (equivalence margin 0.002, reported as intervals). Holm over secondaries. "Underpowered" is a valid outcome. Power is never classified retrospectively.

## Power
Round 5 (multinomial noise only) is an upper bound. Round 6 shows power near 0 at sigma>=0.1. Before test calls, simulate with dev-estimated bias variance; if power < 0.5 at 36 families, run as feasibility/variance study only.

## Ledger and parsing
2,160 calls planned (cap 2,500), allocated dev 432 / estimation / evaluation / repeats; every call logged with model, prompt hash, seed, case, split, role, retries, failure. Deterministic JSON parsing; missing or malformed output counts as failure (uniform defer 0.25). Continuation prompts see no evaluator labels or reference channel. Model revisions frozen before the first call; user confirms any API use.
