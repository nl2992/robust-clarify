# Theory: when one non-answer should stop the questions

Numerical checks: `python -I scripts/check_theory.py` (300 random problems, ~3 s; CSVs in `experiments/theory/`). All three statements below hold on every case: P1 to 4e-15, P2 300/300, P3 73/73 over-asking cases.

## Setting
- Intent θ with belief p. A question q has m answer labels g_q(θ) and cost c(q) > 0.
- The user has a persistent answer propensity s and a conditional error rate η. One reply to q is
  - NULL with probability 1 − s,
  - the true label g_q(θ) with probability s(1 − η),
  - a uniformly wrong label with probability sη/(m − 1).
- The agent's belief is s ~ Beta(a, b), independent of (θ, η) ~ p(θ, η). The reader is perfect (it sees which reply class arrived). The case with reader confusion is handled exactly in code (`ravoi.py`) but not by these closed forms.
- R(p) = min over the terminal menu (answer, conditional answer with cover set S and fallback, abstain) of the expected terminal loss. R is concave in p, as a minimum of linear functions.

## P1. Lemma A (the NULL gate factorises VoI)
**Statement.** For the one-step policy (ask q, then take the best terminal action),
VoI(q) = R(p) − E[R(p after the reply)] = E[s] · G_q, where G_q = R(p) − Σ_r P(r | answered, q) R(p^{q,r}) ≥ 0 does not depend on (a, b).

**Proof.**
1. The reply class (NULL vs answered) has probability 1 − s regardless of θ and η. So a NULL leaves the (θ, η) belief unchanged: p^{NULL} = p.
2. Given an answer, the label distribution depends on (θ, η) only. So P(r | answered) and p^{q,r} do not involve s.
3. Then E[R(after)] = E[1 − s] R(p) + E[s] Σ_r P(r | answered) R(p^{q,r}). Subtracting from R(p) gives E[s] G_q.
4. G_q ≥ 0 by concavity of R (Jensen).

The agent asks some question iff max_q (E[s] G_q − c(q)) > 0. A nominal planner with fixed s_nom (and its own G^nom) over-asks on q exactly when E[s] G_q ≤ c(q) < s_nom G^nom_q.

## P2. Corollary 1 and the NULL-streak count
Let τ = min over q with G_q > 0 of c(q)/G_q (τ = ∞ if no question has positive gain).

**Corollary 1.** The one-step agent asks iff a/(a + b) > τ. One NULL flips ask → stop iff a/(a + b + 1) ≤ τ < a/(a + b). The action taken after the flip is the best terminal action at the unchanged p. In the sandbox this is a conditional answer in 17 of 22 flips (R020).

**Proof.** By P1, asking is worth it iff E[s] > c(q)/G_q for some q, i.e. iff E[s] > τ. After a NULL the Beta posterior is Beta(a, b + 1), so E[s] = a/(a + b + 1), while p, and hence every G_q and τ, is unchanged (step 1 of P1).

**Proposition 2 (questions to a user who never answers).** With horizon T, the depth-1 agent asks exactly
k* = min(T, max(0, ⌈a/τ − a − b⌉))
questions of a user who always replies NULL. A planner with s fixed at the same prior mean asks either 0 or T.

**Proof.** After j NULLs, p is still the starting belief (so τ is fixed) and E[s] = a/(a + b + j). The agent asks at step j iff a/(a + b + j) > τ, i.e. iff j < a/τ − a − b. This condition is monotone in j, so the asks are exactly the steps j = 0, …, k* − 1. A fixed-s planner sees the same E[s] at every step, so it makes the same choice T times.

*Reading.* The number of wasted questions to a non-answering user is set by the prior pseudo-count a and the threshold τ, not by the horizon. On the 300 random problems, 95 start by asking. In 34 of those RA-VoI stops before the horizon while the fixed-s planner keeps asking to T (0.83 vs 1.08 wasted questions on average over all 300, T ≤ 5).

## P3. One-step over-asking bound
**Statement.** Suppose the nominal planner (s_nom ≥ E[s], same (θ, η) belief) asks q* while the true-belief one-step policy stops. The one-step excess expected cost is
Δ = c(q*) − E[s] G_{q*} < c(q*) · (1 − E[s]/s_nom).

**Proof.** Under the true belief, asking q* costs c(q*) − E[s] G_{q*} more than stopping (P1). This is ≥ 0 because the true policy stops. The nominal planner asks, so s_nom G_{q*} > c(q*), i.e. G_{q*} > c(q*)/s_nom. Substituting gives the bound.

*Reading.* The over-asking cost per question grows linearly in the relative overestimate 1 − E[s]/s_nom and is capped by the question cost. In the sandbox the bound holds on all 73 cases where nominal over-asks, and Δ matches the closed form to 4e-15. Over a longer horizon the excess compounds across turns. That is the empirical Fig. 1 (+25% at ρ = 0.2), where no convexity claim is made (A4).

## P4. Switch, not stop (question-dependent answerability)
**Setting.** Each question q has a group g(q). The user's propensity vector u = (s_1, …, s_G) is independent of (θ, η) under the agent's prior, and the reader is perfect.

**Statement.** (a) One-step VoI(q) = E[s_{g(q)}] · G_q, with G_q as in P1. (b) If the groups are independent under the prior, a NULL on a question in group g leaves E[s_{g'}] and every G_q unchanged for g' ≠ g. So every question in another group that was worth asking before the NULL is still worth asking after it. (c) A shared-s agent lowers E[s] for every question after the same NULL, and by Corollary 1 it stops once a/(a + b + 1) ≤ τ, even if a question in another group is still worth asking.

**Proof.** (a) The proof of P1 goes through with s replaced by s_{g(q)}, because the reply class still has probability 1 − s_{g(q)} whatever (θ, η) is. (b) A NULL on group g multiplies the type weight by (1 − s_g). Under an independent prior this factor changes only the marginal of s_g, so E[s_{g'}] is unchanged, and the (θ, η) belief is unchanged (step 1 of P1). Hence E[s_{g'}] G_{q'} − c(q') is unchanged for every q' in g'. (c) is Corollary 1 applied to the shared model.

*Check.* `python scripts/check_prop4.py`: (a) 200/200 to 4.9e-15; (b) 200/200; (c) the grouped agent switches while the shared agent stops in 5 of the 111 problems where both start with the open question. Results are in `notes/answerability.md`.

## What is credited, not claimed
- The Beta answer-rate factorisation is standard for erasure channels and Bayes-adaptive POMDPs (BA-POMDP, BALAF). The contribution here is its use as a decision gate for clarification with a conditional-answer menu, and the exact switch and count statements above.
- Depth > 1 and reader confusion break the closed forms. Those cases are covered by the exact enumeration in `ravoi.py` and the R020 diagnostic, not by a theorem.
