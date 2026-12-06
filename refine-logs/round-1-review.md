# Round 1 Review

- Reviewer: gpt-6.1-sol (codex exec, reasoning effort xhigh), codex session 01a220c9-b36f-71a0-94b8-c1de73785d6a
- Overall: 5.5/10, verdict REVISE
- Scores: Problem Fidelity 8, Method Specificity 4, Contribution Quality 4, Frontier Leverage 8, Feasibility 6, Validation Focus 6, Venue Readiness 4

<details><summary>Raw reviewer response (verbatim)</summary>

**Verdict: REVISE. Overall: 5.5/10**, using the requested weights.

The problem is worthwhile and remains aligned with the anchor. The proposal’s central mechanism is not yet mathematically coherent: it conflates answering with truthfulness, discards necessary posterior dependence, and leaves the regret rule unspecified. The sandbox establishes baseline failure; it does not yet establish that within-dialogue adaptation solves it.

All requested files were read. No files were edited.

| Dimension | Score | Assessment and concrete fix | Priority |
|---|---:|---|---|
| Problem Fidelity | 8 | Preserves the original decision problem, unreliable replies, and API-only constraints. | — |
| Method Specificity | 4 | The factorized state, expected-VoI diagram, joint Bayesian update, and regret objective describe different algorithms. Specify one observation model, sufficient state, and executable decision rule. | **CRITICAL** |
| Contribution Quality | 4 | Bayesian channel learning, minimax regret, and erasure-channel conjugacy are established ideas. Identify a clarification-specific result or demonstrated advantage beyond their assembly. | **CRITICAL** |
| Frontier Leverage | 8 | LLM interpretation and reply extraction combined with CPU planning are appropriate. No additional training machinery is needed. | — |
| Feasibility | 6 | The finite language-to-decision interface remains undefined, and the environment audit contradicts the assumption that all data are ready. Complete one environment and one backbone before expanding. | **IMPORTANT** |
| Validation Focus | 6 | The two claims are focused, but the implemented mixture cannot test persistent-user adaptation, and fixed-\(\rho\) is an insufficient control. Use persistent users and a fixed **full noisy-channel** baseline with matched components. | **CRITICAL** |
| Venue Readiness | 4 | The proposed mechanism has no results, and several advertised guarantees are incorrect or unsupported. Demonstrate adaptive-over-fixed-channel gains before the main-conference claim. | **IMPORTANT** |

**1. NULLs reveal answer propensity, not truthful reliability.**

The proposed channel satisfies
\[
P(\mathrm{NULL})=1-\rho-\mu.
\]
Consequently, NULL counts reveal \(s=\rho+\mu\), rather than \(\rho\). An answered question need not be truthful. The advertised separation into observable \(\rho\) and unobservable \(\mu\) is therefore incorrect.

The smallest repair is:
\[
s=P(\text{non-NULL}),\qquad
\eta=P(\text{wrong}\mid\text{non-NULL}).
\]
For \(m\) answer labels,
\[
K(y\mid\theta,q)=
\begin{cases}
1-s,&y=\mathrm{NULL},\\
s(1-\eta),&y=g_q(\theta),\\
s\eta/(m-1),&\text{otherwise}.
\end{cases}
\]

Learn \(s\) from answered/NULL counts; infer or hedge conditional error \(\eta\). This also avoids independent Beta priors assigning probability to invalid combinations where \(\rho+\mu>1\).

With stationary responses and initially independent \(s\) and \((\theta,\eta)\), the posterior separates into a Beta posterior for \(s\) and a joint posterior over \((\theta,\eta)\). That is a cleaner implementation structure, although the factorization itself remains elementary.

**2. The proposed belief state and VoI calculation lose necessary information.**

For \(\mu>0\), observing an answer generally couples intent and channel parameters:
\[
p(\theta,\rho,\mu\mid h)
\ne b_h(\theta)\,p_h(\rho,\mu).
\]
Keeping only those marginals loses information required for subsequent prediction and updating.

Likewise,
\[
\mathbb E_K[\mathrm{VoI}(b,K)]
\ne \mathrm{VoI}(b,\mathbb E[K])
\]
in general. Averaging known-channel VoI effectively gives the downstream decision access to channel identity.

A concrete counterexample within the proposed noise range:

- Binary intent prior \((0.9,0.1)\), wrong-answer loss \(20\).
- Equal probability of channels \((\rho,\mu)=(1,0)\) and \((0.7,0.3)\).
- Average **known-channel** VoI is \(1\).
- Actual VoI when channel identity is hidden is \(0\).

At ask cost \(0.5\), these calculations choose different actions.

**Fix:** Maintain the necessary joint belief and calculate predictive reply probabilities before optimizing the subsequent answer. For multiple turns, update that joint belief after each hypothetical observation. Remove the current expectation-of-VoI diagram.

“Replace only \(K\)” also understates integration work. Dong’s implementation re-prompts the LLM to estimate hypothetical posterior beliefs; that is not the analytic joint Bayesian update required here. Define a finite adapter containing intents, question-label partitions, terminal actions, and losses. [Dong et al., §4.2](https://arxiv.org/html/2601.06407)

**3. The mathematical claims need narrower statements.**

- **Collapse result:** Correct under a fixed intent prior, positive question costs, and an admissible channel that remains uninformative across every available question and history. Its proof is a basic dominance argument: no information plus positive cost cannot improve Bayes risk. It is useful exposition, not substantial novelty. It does not explain why the particular interval \([0.2,0.9]\), which excludes zero reliability, collapses.
- **Truthful-or-NULL factorization:** Correct for independent initial intent/reliability and a stationary, intent-independent scalar \(\rho\). Beta conjugacy follows immediately.
- **Impatience:** With \(\rho_t=\rho\delta^t\), factorization can survive, but answered/NULL counts alone are insufficient. The likelihood contains
  \[
  \rho^{n_{\rm ans}}\prod_{t\in\mathrm{NULL}}(1-\rho\delta^t),
  \]
  so NULL timing matters and the posterior is generally not Beta.
- **Linear over-asking bound:** Plausible under explicitly bounded losses and matched channel families. In the one-step truthful-or-NULL model, the threshold and linear dependence follow directly from affine ask cost. A standard perturbation bound would not supply the missing novelty. No general bound is currently stated or proved.

**Fix:** Use stationary channels in the main mechanism, state assumptions precisely, and present these results as implementation lemmas unless a stronger decision result emerges.

**4. Minimax regret does not guarantee avoiding never-ask.**

Consider one question, binary intent, immediate-answer risk \(10\), and ask cost \(2\). Let truthful-or-NULL reliability be either \(0\) or \(0.3\).

| Action | Cost at \(\rho=0\) | Cost at \(\rho=0.3\) | Worst regret |
|---|---:|---:|---:|
| Stop | 10 | 10 | 1 |
| Ask | 12 | 9 | 2 |

Deterministic minimax regret chooses **never ask**, despite positive clarification value in the better channel. Randomization changes the optimum, emphasizing that the policy class matters.

Furthermore, subtracting an unspecified “regret hedge” from expected VoI is not equivalent to minimizing whole-policy worst regret. A persistent channel parameter couples decisions across turns.

**Fix:** Define the comparator’s knowledge, deterministic versus randomized policies, and whether the policy commits or replans. The smallest initial implementation is explicit one-step regret over a small conditional-error grid, recomputed after actual replies. Call it a receding decision rule; do not claim exact multi-step minimax optimality. Delete universal noncollapse and unspecified damage-bound claims.

**5. The existing robust solver does not establish the advertised exactness.**

[dp.py](C:/Users/nigel/Desktop/ACL-27/robust-clarify/src/rclarify/dp.py) chooses continuation actions using nominal posteriors, then maximizes costs separately for each intent. Under that rectangular adversary, reliability may depend on intent, so NULL observations need not leave the intent belief unchanged.

A finite counterexample exists even with \(\mu=0\) and horizon one:

\[
b=(0.2,0.2,0.6),\qquad
L=\begin{pmatrix}
0&6&15\\
11&0&7\\
20&18&0
\end{pmatrix}.
\]

Use one question with labels \((0,0,1)\), cost \(0.3\), and \(\rho\in[0.2,0.9]\). The implemented recursion values its ask continuation at \(6.5\) and stops at \(6.4\). A feasible alternative continuation has rectangular worst-case cost **5.86**. Thus the recursion is not the exact robust optimum it is claimed to be.

There is another concrete issue in [channels.py](C:/Users/nigel/Desktop/ACL-27/robust-clarify/src/rclarify/channels.py): `band(0.5,0.9,0,0.3)` omits the feasible-region vertices \((0.9,0.1)\) and \((0.7,0.3)\). Filtering invalid box corners does not enumerate the vertices created by intersecting the box with \(\rho+\mu\le1\).

**Fix:** Distinguish a shared persistent channel from an intent-dependent adversary. Treat the existing solver as a conservative surrogate until its actual optimization problem is validated.

**6. The evidence supports baseline failure, not adaptation.**

The [CSV](C:/Users/nigel/Desktop/ACL-27/robust-clarify/experiments/figures/fig1_overasking.csv) supports approximately **22.5%** excess nominal cost at \(\rho=0.2\) and **31.0%** at \(\mu=0.1\). It contains no adaptive or regret-policy results.

Two controls are essential:

- **Persistent users:** `MixtureChannel.matrix()` averages channels at each turn. For a population containing half always-answer and half never-answer users, a persistent user produces two NULLs with probability \(0.5\); the averaged channel gives \(0.25\). Sample the user channel once per dialogue.
- **An equally informed fixed baseline:** The nominal updater assumes \(\mu=0\), so one misleading answer can eliminate the true intent permanently. Compare against a development-estimated fixed **full channel**, with the same reader, candidates, losses, and horizon. Otherwise gains may come from acknowledging misleading replies rather than learning within the dialogue.

The minimal mechanism test is adaptive versus prior-only versus fixed full channel versus oracle, under persistent heterogeneous users. At horizon one, the in-dialogue-update ablation should coincide because no previous reply exists.

Define a cooperative-user non-inferiority margin and use paired uncertainty estimates. Independent persona simulators support simulator transfer; they do not establish robustness to human users.

**Novelty assessment**

Joint model learning and planning are already the Bayes-adaptive POMDP program; minimax-regret planning is also established. [Ross et al.](https://jmlr.org/papers/v12/ross11a.html), [Rigter et al.](https://arxiv.org/abs/2012.04626)

ClarifyAgent already re-estimates persona and cooperativeness after each reply. The remaining distinction must therefore be the explicit decision calculation and its demonstrated benefit, rather than reliability inference alone. [ClarifyAgent, §6.1](https://arxiv.org/html/2512.21120)

The current proposal has a plausible application contribution, but no established new mechanism beyond these ingredients.

**Simplification Opportunities**

1. Learn answer propensity \(s\); use one small conditional-error model. Remove optional covariates and decay from the main method.
2. Start with one coherent one-step decision rule. Retain multi-step planning and regret only when their ablations justify them.
3. Gate the benchmark campaign on an adaptive-over-fixed-channel sandbox win. The current estimate already implies roughly 144,000 API calls before detailed lookahead accounting; reduce backbone count before weakening baselines.

**Modernization Opportunities**

1. Use structured LLM reply extraction with an explicit observation likelihood or confusion model. A calibrated confidence scalar alone does not specify Bayesian evidence.
2. Preserve partial slot information where available instead of automatically turning every hedge into NULL. No additional learned module is necessary.

**Drift Warning**

No necessary drift. Restricting the entire method to truthful-or-NULL replies would drop the anchored misleading-user problem and must be identified as scope reduction. Leaving the intent estimator unchanged also does not establish robustness to intent-prior misspecification.

**hkustdial idea-evaluator cross-check**

**Higher 5 / Faster 5 / Stronger 7 / Cheaper 6 / Broader 6** — potential, not demonstrated gains. **F1 novelty: CRITICAL in the current technique framing; F3 evaluation validity: CRITICAL if averaged mixtures are retained; F4 baseline strength: CRITICAL without the fixed full-channel control. F2: adaptation is untested, not data-refuted.**

**REVISE:** repair the probabilistic model and decision rule, then demonstrate that learning from this user’s replies beats an equally informed fixed channel. The independent technical cross-check was same-family; its assurance remains provisional.
</details>
