# Round 3 Review

- Reviewer: gpt-6.1-sol (codex exec resume, reasoning effort xhigh), codex session 01a220c9-b36f-71a0-94b8-c1de73785d6a (same thread)
- Overall: 7.75/10, verdict REVISE
- Scores: Problem Fidelity 9, Method Specificity 8, Contribution Quality 7, Frontier Leverage 8, Feasibility 8, Validation Focus 7, Venue Readiness 6

<details><summary>Raw reviewer response (verbatim)</summary>

**Verdict: REVISE. Weighted overall: 7.75/10**, up from 6.95.

The **Problem Anchor is preserved**. The proposal now describes one focused, implementable method. Most round-2 concerns have sound resolutions in the specification. The remaining blockers concern implementation, conditional-response scoring, and evidence—not additional modules or a broader method.

This round adds a better proposal, but no new results establishing the revised headline claim. No files were edited.

| Dimension | Score |
|---|---:|
| Problem Fidelity | 9 |
| Method Specificity | 8 |
| Contribution Quality | 7 |
| Frontier Leverage | 8 |
| Feasibility | 8 |
| Validation Focus | 7 |
| Venue Readiness | 6 |

**W1–W11 resolution audit**

“Resolved in specification” means the proposed fix is adequate; it does not mean its implementation or empirical validation is complete.

| Item | Assessment | Minimal remaining fix |
|---|---|---|
| **W1: general-reader posterior** | **Resolved mathematically.** The mixture representation is correct. | Implement it and the enumeration check. Fit priors through the latent-status likelihood rather than treating reader-corrected counts as observed counts. |
| **W2: joint \(\eta\) inference** | **Pending, honestly acknowledged.** Current code remains erasure-only. | Implement the joint model and test. Replace “implemented model” in the Anchor Check with “proposed model” meanwhile. |
| **W3: lookahead versus budget** | **Resolved in specification.** | Use depth \(\min(2,T-t)\) consistently across policies; retain the exact sandbox reference. |
| **W4: contribution positioning** | **Resolved as positioning.** | Demonstrate the proposed communication advantage; do not restore a novelty claim for factorization. |
| **W5: fixed-channel controls** | **Adequate design; results pending.** | Run the frozen development-selected comparator and update-off control. Freeze only \(s\)-learning in that control; retain the same \(\eta\) inference. |
| **W6: adaptation × conditional answers** | **Adequate design; results pending.** | Run the planned factorial comparison, reporting both complementary and substitutive effects. |
| **W7: conditional burden/execution** | **Partial.** Uniform burden is the right correction, but execution remains ambiguous. | Implement the revised loss and define branch selection without hidden-intent assistance. |
| **W8: cooperative trade-off** | **Not adequately resolved.** Universal Pareto dominance is an unnecessary stronger claim. | Replace it with constrained population-cost selection under the original 2% cooperative margin. |
| **W9: language pilot** | **Adequate plan; evidence pending.** | Complete the existing pilot with frozen reader calibration and held-out evaluation. |
| **W10: thresholds** | **Lemma A repaired; Corollary 1 needs qualification.** | Apply the multi-question and budget corrections below. |
| **W11: stale artifacts** | **Proposal mostly repaired; source cleanup pending.** | Remove the remaining robust-exactness paragraph and synchronize the notes. Label A5 savings as results under the previous conditional-cost model. |

**The mixture claim checks out**

Assume an independent initial \(\operatorname{Beta}(a_0,b_0)\) prior on \(s\), a joint prior on \((\theta,\eta)\), and the stated stationary channel. Write
\[
A_r(\theta,\eta)=\sum_{y\ne\mathrm{NULL}}
K_\eta(y\mid\theta,q)C(r\mid y),
\qquad
N_r=C(r\mid\mathrm{NULL}).
\]
The likelihood is
\[
sA_r(\theta,\eta)+(1-s)N_r.
\]

Multiplying a Beta density by \(s\) increments its answered count; multiplying by \(1-s\) increments its NULL count. Equal-count branches share the same Beta density and can be merged into one weighted \((\theta,\eta)\) table. Consequently, **at most \(t+1\) components suffice after \(t\) replies**.

Two implementation details matter:

- \(W_{t,k}(\theta,\eta)\) must preserve dependence between component identity, intent, and error. It is not a scalar mixture independent of a common intent posterior.
- Normalize jointly over components, intents, and error values.

For prior fitting under general reader confusion, use this same marginal likelihood or EM. Ordinary beta-binomial fitting to hard “corrected counts” is not generally exact.

**Corollary 1 needs a correction to my earlier suggestion**

My last-round statement was insufficiently qualified. The authors followed that suggestion; the correction should be made explicitly.

First, crossing the threshold for one question can cause the agent to ask **another question**. With a fixed candidate set, define
\[
\tau=\min_{q:G_q>0}\frac{c(q)}{G_q}.
\]
For controlled **one-step decisions**, with the same intent/error belief and terminal menu, a perfect NULL gate, and another question still permitted after the NULL, the switch condition is
\[
\frac{a}{a+b+1}\le\tau<\frac{a}{a+b},
\]
provided the best terminal action is conditional.

Second, an actual NULL consumes a question. If it exhausts the budget, stopping is forced regardless of propensity. The existing phrase “with one question left” therefore cannot explain the subsequent switch through that inequality.

**Minimal fix — IMPORTANT:** present the corollary as a controlled one-step result. For actual \(H=2\) dialogues, compare adaptive and update-off decisions at the **same post-NULL history and remaining budget**, excluding budget-forced stops. Treat the corollary as explanatory structure rather than an exact predictor of every multi-step switch.

**W8 should return to the original objective**

“Pareto dominance over every fixed channel” is stronger than cooperative non-inferiority and is not generally achievable. A fixed policy that is already optimal for cooperative users cannot be improved on that coordinate; matching its optimum while changing behavior on shared histories may also be impossible.

Use:
\[
\min_{\lambda} C_{\mathrm{population}}(\pi_\lambda)
\quad\text{subject to}\quad
C_{\mathrm{cooperative}}(\pi_\lambda)
\le 1.02\,C_{\mathrm{cooperative}}(\pi_{\mathrm{reference}}).
\]

**Fix — IMPORTANT:** predeclare the cooperative reference, select the adaptive setting and best fixed comparator under the same constraint on development data, and freeze both. Report the frontiers without requiring universal dominance.

If no point satisfies the constraint, reporting the smallest attainable margin is useful—but it means the original success condition remains unmet.

**Conditional execution is the remaining evaluation blocker**

The native [ClarifyBench evaluator](C:/Users/nigel/Desktop/ACL-27/robust-clarify/external/ClarifyBench/simulation/evaluation.py:196) scores concrete tool-call attempts. “Success if the true branch is executed” does not yet explain **who selects that branch and what information they use**.

This is an unresolved evaluation contract, not evidence that leakage has occurred.

**Fix — CRITICAL:** specify branch selection using information actually available during execution. Charge any additional user selection or interaction, including its possible errors. The scorer must not inspect hidden intent and select the correct proposed branch.

If ClarifyBench cannot support such terminal responses, use it for the adaptation comparison and make an already-planned environment with legitimate conditional answers the conditional-response pilot. This preserves the research problem without inventing a new benchmark.

Also rerun A5 under the unconditional burden. Its previous 28–63% savings do not establish savings under the newly specified utility.

**Is the contribution now sharp enough for ACL main?**

It is **sharp enough to organize an ACL main submission around**:

> Reply history changes whether an agent should seek more information or provide a useful conditional response, beyond what a fixed noisy-user model achieves.

That is a focused, clarification-specific empirical contribution. The corrected attribution to BALAF and Bayesian planning is appropriate. The threshold corollary explains the mechanism; it does not supply substantial novelty alone.

The **single change most likely to raise Contribution Quality and Venue Readiness** is a completed, matched language experiment showing that updating user propensity causes a useful communication-action change and lowers cost beyond both the tuned fixed channel and update-off control, using legitimate conditional responses. Further machinery would contribute less.

**Prioritized action items**

1. **CRITICAL:** implement joint \(\eta\) inference and the general-reader mixture; pass the planned tiny enumeration check.
2. **CRITICAL:** settle the conditional-execution contract, then run the existing matched controls and conditional-menu comparison under misleading replies.
3. **IMPORTANT:** replace universal dominance with the constrained cooperative criterion; correct the corollary and switch diagnostic.
4. **IMPORTANT:** complete the one-environment language pilot before expansion. Distinguish demonstrated erasure results from the newly proposed model.
5. **MINOR:** synchronize code comments, notes, and cost-model qualifications. No additional method component is needed.

**Simplification Opportunities**

- Retain one Bayesian policy and one shared action menu.
- Drop universal dominance as a requirement.
- Keep regret as a diagnostic.

**Modernization Opportunities**

The structured reader and measured observation likelihood are sufficient. No additional training, model, or agent module is needed.

**Drift Warning**

No necessary problem drift. W8 introduces avoidable **claim expansion**, rather than solving a different problem. Reverting to constrained non-inferiority preserves the original anchor. Misleading replies must remain in the completed method.

**hkustdial idea-evaluator cross-check**

**Higher 6 / Faster 5 / Stronger 7 / Cheaper 7 / Broader 6.**

- **F1 novelty:** remaining risk; resolve through the matched communication-decision result.
- **F2 data-refuted mechanism:** no fatal flaw; cooperative non-inferiority remains unachieved.
- **F3 evaluation validity — CRITICAL pending:** define conditional execution without hidden-intent assistance.
- **F4 baseline strength:** repaired in design; execute the fixed and update-off controls.

**Precisely what would support READY:** the corrected specification implemented and checked; valid conditional execution; the planned comparison demonstrating the claimed mechanism; and evidence meeting the original ≥10% improvement against the strongest named baseline, cooperative non-inferiority, and three-environment success condition. A narrower result could still support a useful paper, but should be labeled as a revised claim rather than fulfillment of that anchor.

The independent technical cross-check remains same-family and provisional.
</details>
