# Round 2 Review

- Reviewer: gpt-6.1-sol (codex exec resume, reasoning effort xhigh), codex session 01a220c9-b36f-71a0-94b8-c1de73785d6a (same thread as round 1)
- Evidence added this round: notes/stage_a_results.md, experiments/stage_a/*.csv
- Overall: 6.95/10, verdict REVISE
- Scores: Problem Fidelity 9, Method Specificity 6, Contribution Quality 6, Frontier Leverage 8, Feasibility 8, Validation Focus 6, Venue Readiness 6
- Earlier attempt (2026-11-28 ~06:20Z) failed with a Codex usage limit; this is the retry after reset.

<details><summary>Raw reviewer response (verbatim)</summary>

**Verdict: REVISE. Weighted overall: 6.95/10**, up from 5.5.

The **Problem Anchor is preserved**, and the dominant contribution is substantially sharper. Stage A now supplies credible evidence that persistent-user adaptation can help. The remaining blockers are specific and repairable: the reader model breaks the claimed factorization, the fixed-channel comparison needs strengthening, and adaptation has not yet been tested alongside conditional answers or misleading replies.

I read the requested documents, code, tests, and CSVs. No files were edited.

| Dimension | Score | Assessment and necessary fix |
|---|---:|---|
| Problem Fidelity | 9 | Preserves the anchored actions, unreliable replies, and resource constraints. Keep misleading users in the implemented method. |
| Method Specificity | 6 | **CRITICAL:** reconcile the general reader confusion matrix with the posterior representation; implement the proposed joint error model. |
| Contribution Quality | 6 | **CRITICAL:** center the contribution on history-dependent communication decisions, rather than Bayesian factorization itself. |
| Frontier Leverage | 8 | Structured LLM interpretation and reply extraction with CPU planning remain appropriate. |
| Feasibility | 8 | The smaller state, existing sandbox, and one-environment pilot make the plan credible. |
| Validation Focus | 6 | **CRITICAL:** add a development-selected fixed policy and update-off control; evaluate adaptation with the same conditional-action menu. |
| Venue Readiness | 6 | **IMPORTANT:** cooperative non-inferiority currently fails, and the language/noisy-reader generalization remains untested. |

**What Stage A establishes**

The corrected results supersede the earlier figures. The new evidence supports baseline degradation and a useful adaptive policy under persistent, truthful-or-NULL users. The conditional-action enumeration and uncertainty-set vertices have also been repaired.

However, the headline adaptive advantage depends strongly on the comparator:

| Policy | A6 population cost |
|---|---:|
| Population-mean fixed channel, \(\rho=0.6\) | 11.6411 |
| Nominal, \(\rho=0.9\) | 11.2446 |
| Exhibited fixed policy, \(\rho=0.44\) | **10.9304** |
| Bayes-adaptive population prior | **10.5339** |
| Per-user oracle | 9.7071 |

The additional fixed-policy result comes from an independent calculation reproducing the A6 recursion and reported rows, followed by a fixed-\(\rho\) sweep. It is an exhibited stronger constant, **not a claim of the globally optimal fixed policy**.

Thus adaptation improves cost by:

- **9.51%** versus the population mean;
- **6.32%** versus nominal;
- **3.63%** versus the exhibited fixed policy.

Recovering approximately **46% of the nominal-to-oracle gap** is correctly reported. But the original 10% improvement target remains unmet.

Reliable-user cost is **3.53% above nominal/oracle**, exceeding the 2% non-inferiority margin. A6 evaluates reliable users at \(\rho=0.9\); perfectly cooperative users should also be checked separately.

**Fix — CRITICAL:** select the fixed policy by development-set decision cost, rather than automatically using the population mean. Freeze it before evaluation. Add the promised control that starts from the same population prior but disables online \(s\)-updating.

A6 currently changes both the representation of population uncertainty and the updating policy relative to the mean plug-in. Without that control, it does not isolate how much benefit comes specifically from learning within the dialogue. Its prior is also constructed from the known synthetic population, rather than estimated through the proposed development-data procedure; label that distinction explicitly.

**Lemma A and the factorization**

Under the intended ideal observation model, both claims are correct.

Let
\[
R(p)=\min_{a\in\mathcal A_{\rm terminal}}\mathbb E_p[L(a,\theta)],
\]
where the terminal menu includes ordinary answers, conditional answers, and abstention. Define
\[
G_q=R(p)-\mathbb E_{r\mid\mathrm{answered},q}
                 [R(p^{q,r})].
\]

If NULL is observed correctly and \(s\) is independent of \((\theta,\eta)\), then
\[
\mathrm{VoI}(q)=\mathbb E[s]G_q,
\qquad
\text{ask iff }\mathbb E[s]G_q>c(q).
\]

Two qualifications are needed:

1. The “over-asks exactly when” statement is a **one-step, per-question** comparison with a common current belief and terminal menu. It is not an exact characterization of multi-step over-asking.
2. Its upper threshold should be \(s_{\rm nominal}G_q^{\rm nominal}\). The stated \(G_q(\eta=0)\) assumes \(s_{\rm nominal}=1\); the Stage A nominal planner instead uses \(s_{\rm nominal}=0.9\).

With multiple candidate questions, characterize stopping through the maximum net value over questions, rather than treating a bad selected question as equivalent to all clarification being worthless.

The posterior factorization
\[
p(s,\theta,\eta\mid h)
=
\operatorname{Beta}(s;a_0+n_{\rm ans},b_0+n_{\rm NULL})
\,p(\theta,\eta\mid h)
\]
is exact under stationary, intent-independent answer propensity, independent initial priors, and correctly observed NULL/non-NULL status.

**The unrestricted reader matrix violates those assumptions.** The revision allows \(C(r\mid y)\) over labels and NULL. Then
\[
P(r\mid s,\theta,\eta,q)
=(1-s)C(r\mid\mathrm{NULL})
+s\sum_yK_\eta(y\mid\theta,q)C(r\mid y).
\]
If the reader confuses NULL with answers, this generally couples \(s\), intent, and conditional error. The stated count update and \(P(\mathrm{NULL})=b/(a+b)\) are no longer generally valid.

**Fix — CRITICAL:** retain the simple factorization as the perfect-NULL-gate special case. For the actual learned reader, use a small exact mixture:
\[
p_t(s,\theta,\eta)
=\sum_{k=0}^{t}W_{t,k}(\theta,\eta)
  \operatorname{Beta}(s;a_0+k,b_0+t-k).
\]
Each observation branches over latent answered versus NULL status; branches with the same answer count merge. There are at most **\(t+1\) components**, hence four after three replies. This extends the existing state without adding another learned module. Lemma A remains an ideal-gate lemma; use the full predictive calculation with general \(C\).

The current [adaptive.py](C:/Users/nigel/Desktop/ACL-27/robust-clarify/src/rclarify/adaptive.py) implements the erasure-only special case. Joint \(\eta\) inference and reader-error inference remain proposed work.

**The single sharpest contribution available**

> **Reply history can justify switching from another clarification question to a useful conditional answer, even when the intent belief has not changed.**

Under the ideal gate, a NULL leaves intent uncertainty unchanged but lowers the expected value of further interaction. With one question remaining, a switch occurs when
\[
\frac{a}{a+b+1}\le \frac{c(q)}{G_q}<\frac{a}{a+b},
\]
provided the best terminal response is conditional.

This supplies a precise, testable explanation of a communication decision. The threshold is an explanatory corollary, not sufficient novelty by itself.

A5 and A6 establish its ingredients separately:

- A5 evaluates conditional answers using channel-oracle policies.
- A6 evaluates adaptation with `cond_k=()`.

**Fix — CRITICAL:** combine them in one matched comparison: adaptive versus fixed channel, each with and without the same conditional-action menu. Include misleading replies in this comparison. Do not presume that the two mechanisms reinforce each other: cheap conditional answers may reduce the remaining value of adaptation. Characterizing that operating region would be informative.

**Novelty assessment**

Stage A changes my assessment from “plausible but untested mechanism” to “working special case with measurable headroom.” It does **not** establish new inference machinery.

A close predecessor deserves explicit discussion: *Bayesian Active Learning with Abstention Feedbacks* already uses separate hypothesis and abstention beliefs, updates both after a label, and updates only abstention beliefs after a non-answer. Consequently, the NULL-versus-answer decomposition cannot carry the clarification-specific novelty claim. [BALAF, §4 and Algorithm 1](https://arxiv.org/html/1906.02179)

**Fix — CRITICAL positioning:** credit that machinery and distinguish the objective: short-horizon, consequence-sensitive choice among asking, answering, conditional answering, and abstaining, with misleading replies and a language observation interface. The strongest paper would demonstrate why this action choice matters beyond estimating response propensity more accurately.

**Remaining prioritized fixes**

1. **CRITICAL — Complete one coherent observation model.** Implement joint intent/error inference and the reader correction above. Check its predictive probabilities and Bayesian value against enumeration on a tiny problem. Specify both the lookahead depth and total dialogue budget; truncated lookahead is not full-episode optimality.

2. **CRITICAL — Establish attribution with stronger controls.** Use the development-selected fixed full channel, explicit update-off policy, and matched conditional-action comparison. Keep reader, candidate questions, losses, and horizon identical. This is the minimum evidence package for the central claim.

3. **IMPORTANT — Validate the conditional-answer utility.** In [dp.py](C:/Users/nigel/Desktop/ACL-27/robust-clarify/src/rclarify/dp.py), the conditional penalty is charged only when the true intent belongs to the cover set; a correct fallback receives zero penalty. That is a modeling choice, not another optimization error. If the penalty represents response length or reading burden, charge it across all intents. Otherwise justify its path-dependent meaning. Permit only conditional responses that the answerer can produce and the environment can legitimately score.

4. **IMPORTANT — Resolve the cooperative trade-off on development data.** Do not assume a tighter prior will close the gap: its population-mean plug-in limit already performs worse on reliable users. Select prior settings against the population-cost/non-inferiority trade-off, freeze them, and retain the 2% evaluation margin. If no setting meets both requirements, narrow the performance claim explicitly.

5. **IMPORTANT — Run the planned language pilot after these controls.** One environment and one backbone are sufficient initially. Establish that measured reader errors and realizable conditional responses preserve the mechanism before expanding.

6. **MINOR — Synchronize the written claims.** Replace superseded numbers and the “round 2 unavailable” header. Remove the remaining robust-exactness paragraph in `dp.py`. Withdraw the A4 convexity claim: at \(\hat\rho=0.75\), the CSV violates convexity. Describe the observed trend instead. Report the regret ablation regardless of whether it helps.

**Simplification Opportunities**

- Keep one Bayesian policy; move regret variants to diagnostics.
- Use the same terminal menu to connect adaptation and conditional answering.
- Preserve the one-environment, one-backbone rollout until the mechanism comparison passes.

**Modernization Opportunities**

- Incorporate the structured reader’s measured confusion likelihood directly into inference.
- Preserve partial answers through that observation model. Additional agent modules or training are unnecessary.

**Drift Warning**

**NONE for these repairs.** The anchor remains intact. Presenting the erasure-only implementation as the completed method would silently drop misleading users; conditional answering is already part of the anchor.

**hkustdial idea-evaluator cross-check**

**Higher 6 / Faster 5 / Stronger 7 / Cheaper 7 / Broader 6.** **F1 novelty: CRITICAL positioning risk**—credit abstention-aware Bayesian learning and establish the communication-decision contribution. **F4 baseline strength: CRITICAL if unchanged**—use the development-selected fixed policy and update-off control. **F3 evaluation validity: IMPORTANT**—validate reader inference and conditional utilities. **F2: no fatal refutation**; adaptation helps, while cooperative non-inferiority remains an unmet requirement.

The independent technical cross-check remains same-family and provisional.
</details>
