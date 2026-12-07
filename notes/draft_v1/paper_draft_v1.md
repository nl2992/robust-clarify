# Over-asking from estimated reply channels: a decision analysis of one-question clarification

(Draft 1, 2026-12-04. Numbers trace to notes/round*_results.md and notes/human_reply_results.md. Citations use pandoc keys from notes/draft_v1/refs_v1.bib.)

## Abstract

An assistant that can ask one clarifying question must decide whether asking is worth its cost. The value-of-information rule needs the probability of each reply given each intent, which in practice is estimated from a few sampled model replies. We measure what estimation error does to the ask-or-stop decision in a controlled one-question setting built from RegretBench, separating finite-sample error from systematic misestimation of reply reliability. When replies are reliable, asking beats never asking at every sample size we tried. On the (0.7, 0.2) mistaken-reply profile the plug-in rule has higher loss than never asking by 0.0254, 0.0148, 0.0076 and 0.0021 at 5, 10, 50 and 200 samples per intent, and is 0.0006 better only with the exact channel. On a random per-intent profile asking still wins, and a sensitivity analysis shows the sign on (0.7, 0.2) also flips with a lower question cost, a higher deferral loss or a continuation map that knows how replies mislead. Harmful asks fall from 484 per 1,000 task-draws at ten samples to 113 at 200 and to none with the exact channel. A constant penalty of 0.02 on the estimated ask risk, which is a higher question cost, closes 18 to 86 percent of the gap to the oracle under sampling error, and 7 to 87 percent under overstated reliability with an absolute gain of at most 0.0112. With parameters frozen in advance on 3,407 records of a second release, it lowers loss by 0.0035 and 0.0046 on one mistaken profile. A total-variation ball gives no consistent gain over it. In a small check with two raters and a local 3B forecaster, the penalty changed no decision, and one auditor judged 19 of 74 selected test items underspecified.

## 1 Introduction

Clarification questions cost the user time, so an assistant should ask only when the answer is likely to change what it does. Value-of-information rules formalise this. They compare the risk of acting on the current belief with the expected risk after one reply, plus the cost of the question [@howard1966; @rao2018; @dong2026voi]. Recent work builds benchmarks and training methods for deciding when to ask [@sage2026; @deng2026; @cigask; @askbench].

The rule needs a reply channel: the probability that a user with intent θ answers question q with reply y. Existing methods obtain it from sampled or simulated replies. With a handful of samples per intent the estimated gain from asking is noisy, and the rule asks whenever the estimate is positive, so noise alone can produce asks. A systematic mismatch, such as overstated user reliability, makes the forecast wrong on average. We ask how much each changes the decision, in loss, compared with never asking. We fix the belief, the continuation after each reply and the loss, and vary only the channel the controller sees. The study makes five points.

1. On a fixed-reliability mistaken-reply profile the plug-in rule has higher loss than never asking at 5 to 200 samples per intent (by 0.0254 down to 0.0021) and is slightly better only with the exact channel. On reliable replies asking wins at every sample size (Sections 5.1 and 5.2). The sign is conditional on the question cost, the deferral loss and the continuation map (Section 5.7).
2. The excess comes from finite-sample error. Harmful asks fall with the sample size and vanish with the exact channel (Sections 5.2 and 5.4).
3. A forecast that overstates reliability causes larger losses where there is headroom. A constant penalty closes 7 to 87 percent of that gap, with an absolute gain of at most 0.0112 (Section 5.3).
4. The penalty closes 18 to 86 percent of the sampling-error gap at a cost of at most 0.0002 on reliable replies (Section 5.2), and lowers loss by 0.0035 and 0.0046 on one mistaken profile of a second release with frozen parameters (Section 5.5). A total-variation ball adds no consistent gain, and neither method helped in the confidently wrong forecasts we built (Section 5.6, Appendix B).
5. A small human check does not reproduce the over-asking. With a 3B local forecaster and two raters, the penalty changed no decision. One auditor judged 19 of 74 selected test items underspecified: the stated goal does not determine the benchmark's reference reply (Section 6).

Figure 1 shows where each error enters the decision. This is an exploratory analysis: parameters were chosen on development families and one evaluation on fresh families was frozen in advance. Appendix A lists seeds, grids and repetitions; we do not claim a complete inventory of every run.

![Figure 1. (a) Channel error enters the ask-or-stop decision through the estimated channel, either as sampling error or as a systematic shift; a constant penalty acts on the ask risk. (b) Harmful asks of the plug-in rule fall with the number of samples per intent and vanish with the exact channel (Table 1). Source: `notes/draft_v1/figures/fig_mechanism.py`.](figures/fig_mechanism.png)

## 2 Setting

A task has a set of possible intents, a prior over them, a set of executable actions plus a deferral action, and up to three clarification questions. Acting with the wrong action costs 1. Deferral costs 0.25. Each question costs 0.05. A question partitions the intents into two to four reply values.

The controller chooses between stopping and asking one question. Stopping takes the best action under the prior, or defers. Asking question q yields a reply y, after which a fixed continuation map μ picks an action. The ask risk is the question cost plus the expected loss of that continuation, averaged over intents and replies under the controller's channel. The controller asks only if the lowest ask risk is strictly below the stop risk. Ties go to stop. Writing b for the belief, K_q for the channel of question q (the controller sees an estimate of it; the true channel belongs to the evaluator), θ for the intent, y for the reply and L for the loss, the ask risk of question q is

R(q) = c_q + Σ_θ Σ_y b(θ) K_q(y | θ) L(μ_q(y), θ),

with question cost c_q, and the controller asks if min_q R(q) < min over actions a of Σ_θ b(θ) L(a, θ).

We compare four controllers that differ only in the channel used to score asking. The plug-in controller uses the estimated channel directly. The penalty controller adds a constant to every ask risk. The total-variation controller scores each ask under the worst channel within a total-variation ball around the estimate, with radius m over the square root of the sample size. The oracle controller uses the true channel and is a diagnostic only. Scoring against the worst channel in a ball follows robust control with uncertain transition matrices [@robustmdp].

The controller sees the belief, the loss, the question cost and, for each question, which reply value each intent would give under a truthful reply (the question's partition). This is the disclosure of the intent set noted in Section 3. The continuation map is built from that partition and the reference channel (0.8, 0). The evaluator alone holds the true reply channel, meaning how often each intent actually gives each reply including mistakes and erasures, and the realised loss. A guard rejects any policy input that carries evaluator-side fields.

## 3 Data

The primary source is the RegretBench ProductRecommendation release [@regretbench], with 377 clarification graphs. We keep 289 that have two to eight intents, at most three questions, and facets that identify the intent. We choose one representative item per intent as the action. This modification discloses the intent set to the controller, so our results do not describe native RegretBench performance.

For a check on fresh tasks we use the OpenDomainQA release of the same benchmark, whose records derive from AmbigDocs [@lee2024ambigdocs] and a CondAmbigQA-related source [@li2025condambigqa]. Of 6,286 records, 3,407 meet the same conditions. Parameters were never tuned on these records.

On ProductRecommendation, the experiments use the 176 of the 289 tasks that have at least two questions (development 94 tasks in 93 families, test 82 in 77; Appendix A.4). Splits group by family, which the adapter builds from the first 60 characters of the normalised prompt text (Appendix A.3). Development families set the penalty and radius. The remaining families are used for evaluation. We report which results come from families that were reused across analysis rounds and which come from the single frozen evaluation.

## 4 Simulated reply channels

Real reply behaviour is not available at scale, so we simulate channels as stress tests. Each reply is truthful with probability ρ, misleading with probability μ spread over the other values, and empty otherwise. Our profiles are truthful (1.0, 0), an erasure profile (0.75, 0) and two mistaken profiles (0.7, 0.2) and (0.5, 0.3). A fifth profile draws a different truthful probability for every intent from a uniform distribution on 0.4 to 1.0 and puts the rest on one random wrong value. The controller sees an estimate built from n sampled replies per intent, with n of 10 or 50 in most runs (the sample-size sweep of Section 5.2 also uses 5, 200 and the exact channel). The ProductRecommendation runs use each task's first two questions. The true channel is used only for scoring.

These channels are not models of people. They show how the controllers behave when the estimate is noisy (sampling error, with the exact channel as an endpoint) and when it overstates or understates reliability by construction (Section 5.3).

## 5 Results on simulated channels

### 5.1 Headroom and the always-stop baseline

In the unshifted sampling experiments, the oracle has substantial headroom over the plug-in rule only when replies are mistaken (its gain is at most 0.0002 on the truthful and erasure profiles). A forecast that understates reliability also gives the oracle an advantage on truthful replies (0.0057, Table 2). On the (0.7, 0.2) profile of the OpenDomainQA records its gain in the frozen evaluation (Section 5.5) is 0.0168 at n of 10 and 0.0088 at n of 50. 
Absolute losses give a second reference point. They come from a separate two-draw run with a different seed, so its penalty reductions (0.0037 and 0.0045) differ slightly from Table 3 (0.0035 and 0.0046). Asking is worth its cost when replies are truthful (loss 0.053 against 0.230 for never asking). On the (0.7, 0.2) and (0.5, 0.3) profiles it is not for the plug-in and penalty controllers at the sample sizes we ran, and on the random per-intent profile it is (Section 5.5). At n of 10 on (0.7, 0.2) the plug-in loss is 0.2461, the penalty loss 0.2424, the oracle loss 0.2288 and the always-stop loss 0.2290; the oracle asks almost never. The pattern holds at n of 50 (0.2383, 0.2338, 0.2295, 0.2298). On the ProductRecommendation tasks, always-stop beats the plug-in rule and the penalty at n of 5, 10 and 50 (Table 1b). At n of 200 the penalty is 0.0004 below always-stop with an interval that includes zero, and with the exact channel both are 0.0006 below. The value of a correction therefore depends on whether such profiles occur where never asking is not an option.

### 5.2 Sampling error alone

We estimate the channel from n sampled replies per intent and compare with the exact channel. Table 1 shows the (0.7, 0.2) profile on 176 ProductRecommendation tasks with at least two questions, six draws each. Table 1b gives paired intervals that resample task families.

| n | plug-in asks | harmful asks | plug-in loss | penalty loss | oracle loss | always-stop | gap closed by penalty |
|---|---|---|---|---|---|---|---|
| 5 | 0.593 | 0.571 | 0.2389 | 0.2337 | 0.2128 | 0.2135 | 20% |
| 10 | 0.503 | 0.484 | 0.2305 | 0.2277 | 0.2149 | 0.2157 | 18% |
| 50 | 0.333 | 0.312 | 0.2221 | 0.2178 | 0.2139 | 0.2145 | 52% |
| 200 | 0.138 | 0.113 | 0.2200 | 0.2175 | 0.2171 | 0.2179 | 86% |
| exact | 0.022 | 0.000 | 0.2155 | 0.2156 | 0.2155 | 0.2162 | not applicable |

Table 1. Sampling error alone. A harmful ask is one where the plug-in rule asks and the true ask risk exceeds the stop risk. Rates are shares of task-draws.

| n | penalty minus plug-in | penalty minus always-stop | plug-in minus always-stop | oracle minus always-stop |
|---|---|---|---|---|
| 5 | −0.0052 [−0.0068, −0.0037] | +0.0201 [+0.0178, +0.0224] | +0.0254 [+0.0228, +0.0279] | −0.0008 [−0.0015, −0.0002] |
| 10 | −0.0028 [−0.0036, −0.0021] | +0.0120 [+0.0104, +0.0135] | +0.0148 [+0.0132, +0.0164] | −0.0008 [−0.0014, −0.0002] |
| 50 | −0.0043 [−0.0050, −0.0037] | +0.0033 [+0.0025, +0.0041] | +0.0076 [+0.0065, +0.0087] | −0.0006 [−0.0011, −0.0002] |
| 200 | −0.0024 [−0.0030, −0.0020] | −0.0004 [−0.0010, +0.0002] | +0.0021 [+0.0012, +0.0029] | −0.0007 [−0.0014, −0.0002] |
| exact | +0.0001 [0.0000, +0.0001] | −0.0006 [−0.0012, −0.0001] | −0.0006 [−0.0012, −0.0002] | −0.0006 [−0.0012, −0.0002] |

Table 1b. Paired loss differences on the (0.7, 0.2) profile (negative favours the first controller), with 95 percent intervals from resampling 176 tasks' families (B of 2,000; `scripts/table1_intervals.py`). The 176 tasks pool development and test families, and these families were also used in earlier analysis rounds.

Harmful asks fall steadily with n and are zero with the exact channel, so in these constructions the over-asking comes from finite-sample estimation. It remains at 0.113 at n of 200. We cannot say from these runs whether bias or variance of the estimator drives it. On the truthful profile plug-in and oracle are equal at every n, and the penalty costs +0.0001 to +0.0002.

### 5.3 Systematic mismatch

We then shift the forecast so that it overstates reliability by 0.1 or 0.2, moving wrong-reply mass to the truthful reply. The shift is applied to the exact channel and to a channel estimated from 50 samples per intent. Table 2 gives every shifted configuration we ran on the two mistaken profiles, plus the understated case.

| forecast | profile | plug-in asks (harmful) | plug-in loss | penalty loss | oracle loss | always-stop | penalty gain of headroom | gap closed |
|---|---|---|---|---|---|---|---|---|
| overstated 0.1, exact | (0.7, 0.2) | 0.797 (0.775) | 0.2394 | 0.2363 | 0.2156 | 0.2161 | 0.0030 of 0.0238 | 13% |
| overstated 0.1, exact | (0.5, 0.3) | 0.021 (0.021) | 0.2197 | 0.2188 | 0.2187 | 0.2187 | 0.0009 of 0.0010 | 87% |
| overstated 0.2, exact | (0.7, 0.2) | 0.931 (0.909) | 0.2570 | 0.2538 | 0.2160 | 0.2167 | 0.0032 of 0.0410 | 8% |
| overstated 0.2, exact | (0.5, 0.3) | 0.782 (0.782) | 0.3347 | 0.3267 | 0.2178 | 0.2178 | 0.0080 of 0.1169 | 7% |
| overstated 0.1, n of 50 | (0.7, 0.2) | 0.845 (0.818) | 0.2453 | 0.2418 | 0.2160 | 0.2169 | 0.0035 of 0.0293 | 12% |
| overstated 0.1, n of 50 | (0.5, 0.3) | 0.125 (0.125) | 0.2341 | 0.2229 | 0.2166 | 0.2166 | 0.0112 of 0.0175 | 64% |
| overstated 0.2, n of 50 | (0.7, 0.2) | 0.937 (0.915) | 0.2575 | 0.2534 | 0.2142 | 0.2149 | 0.0041 of 0.0433 | 9% |
| overstated 0.2, n of 50 | (0.5, 0.3) | 0.808 (0.808) | 0.3406 | 0.3300 | 0.2164 | 0.2164 | 0.0105 of 0.1242 | 8% |
| understated 0.1, exact | truthful | 0.828 (missed asks 0.108) | 0.0609 | 0.0647 | 0.0552 | 0.2149 | penalty adds +0.0039 | not applicable |

Table 2. Shifted forecasts (`scripts/sweep_sample_size.py`). "Penalty gain of headroom" is the loss reduction against the plug-in rule, then the plug-in-to-oracle gap.

The share of the gap closed varies from 7 to 87 percent and tracks the headroom. Where the shift leaves the forecast asking rarely (0.1 on (0.5, 0.3): 0.021 asked exact, 0.125 at n of 50), headroom is 0.0010 and 0.0175 and the penalty closes 87 and 64 percent. Where it makes the forecast ask often, headroom is 0.024 to 0.124 and the penalty closes 7 to 13 percent. The absolute gain stays between 0.0009 and 0.0112, so a large percentage can come with a negligible gain. Losses in the large-headroom rows reach 0.3406 against 0.2164 for never asking. When the forecast understates reliability, the penalty adds loss. We do not claim a general rule for when a constant penalty recovers a mismatch.

### 5.4 Why harmful asks arise

Let A_q = R_stop − R_q be the true advantage of asking question q, so asking helps when A_q is positive. The controller computes an estimate Â_q with error e_q = Â_q − A_q, picks the question with the largest Â_q, and asks if that estimate exceeds the penalty λ (zero for the plug-in rule). An ask is harmful when the chosen question has A_q < 0. Three things follow from the construction.

First, with the exact channel e_q = 0, so a harmful ask is impossible. The zero at the exact endpoint in Table 1 is therefore structural, and only the rate at which it is approached with n is empirical. Second, taking the largest of up to three noisy estimates biases the chosen Â_q upward, so asks can occur when every A_q is slightly negative. Third, the penalty moves the threshold from 0 to λ. It removes every ask with 0 < Â_q ≤ λ, helpful or not. A removed ask has true advantage A_q = Â_q − e_q ≤ λ − e_q, so with the exact channel it gives up at most λ per helpful ask, and under estimation error it can give up more.

What the tasks and the loss values decide is the distribution of A_q. The map μ is built for a channel with reliability 0.8 and no misleading replies. On the (0.7, 0.2) profile, replies mislead more often than the map assumes, so A_q is mostly negative once the question cost of 0.05 is paid. The oracle asks in 0.022 of task-draws there on ProductRecommendation (0.010 on OpenDomainQA), against 0.93 on the truthful profile, and the gain available to it over never asking is only 0.0006 to 0.0008 (Table 1b). A harmful ask costs |A_q|. Dividing the oracle-to-plug-in gap by the harmful-ask rate gives a rough 0.034 per harmful ask on OpenDomainQA at n of 10 (0.0173 over 0.516) and 0.032 on ProductRecommendation (0.0156 over 0.484). These are ratios, not measured harmful-ask costs, because the gap also contains missed asks and poorer question choices; they sit inside the range of cell-average advantages below. The construction fixes only the mechanism: exact scoring cannot ask harmfully, and noise can. The sign of the loss against never asking, and its scale, depend on how many tasks have A_q near zero, which we measure and do not derive.

On the (0.7, 0.2) profile of OpenDomainQA at n of 10, the plug-in controller asks in 522 of every 1,000 record-draws (3,407 records, two draws each), and in 516 of them asking has a true risk above stopping. The penalty flips 94.8 asks to stops per 1,000 record-draws. Of those, 93.9 avoid a harmful ask, for a gain of 3.74 per 1,000, and 0.9 suppress a useful ask, for a loss of 0.02 per 1,000. With the exact channel the plug-in controller asks in 10 per 1,000 and none are unnecessary.

The flipped asks are marginal. Their estimated advantage averages +0.011 and their true advantage is negative, with profile averages from −0.026 to −0.154, so a penalty of 0.02 sits above most of them. The pattern resembles the optimizer's curse [@smith2006]. The penalty equals raising the question cost from 0.05 to 0.07.

### 5.5 Frozen evaluation on fresh families

We froze λ of 0.02 and a radius m of 0.1 at n of 10 and 0.25 at n of 50 from development families, then ran once on the 3,407 OpenDomainQA records. Table 3 gives the loss change relative to the plug-in controller; negative is better.

| n | profile | penalty | TV ball |
|---|---|---|---|
| 10 | truthful | +0.0001 | +0.0003 |
| 10 | erasure | +0.0002 | +0.0005 |
| 10 | (0.7, 0.2) | −0.0035 [−0.0038, −0.0033] | −0.0057 [−0.0060, −0.0054] |
| 10 | (0.5, 0.3) | −0.0050 | −0.0070 |
| 10 | random per intent | −0.0020 [−0.0023, −0.0016] | −0.0027 |
| 50 | truthful | +0.0001 | +0.0004 |
| 50 | erasure | +0.0002 | +0.0006 |
| 50 | (0.7, 0.2) | −0.0046 [−0.0048, −0.0044] | −0.0069 [−0.0071, −0.0066] |
| 50 | (0.5, 0.3) | −0.0001 | −0.0001 |
| 50 | random per intent | −0.0000 [−0.0001, +0.0001] | +0.0007 [+0.0005, +0.0009] |

Table 3. Loss change relative to the plug-in controller on 3,407 fresh records. Intervals resample records, and each record is its own family here.

The penalty gains on the (0.7, 0.2) profile are 21 and 52 percent of the oracle gain at the two sample sizes. On the random profile the gain is smaller, and at n of 50 it is negligible at the reported precision (the interval spans zero) where the oracle itself gains only 0.0023. The same run gives losses against never asking (plug-in, penalty and oracle minus always-stop). On (0.7, 0.2) they are +0.0166 [+0.0162, +0.0170], +0.0130 and −0.0002 at n of 10, and +0.0086, +0.0040 and −0.0002 at n of 50. On (0.5, 0.3) they are +0.0129, +0.0080 and 0.0000 at n of 10, and +0.0001, 0.0000 and 0.0000 at n of 50, approximately zero at the reported precision. On the random per-intent profile asking beats never asking for the plug-in rule (−0.0080, −0.0181), the penalty (−0.0100, −0.0181) and the oracle (−0.0204 at both). So of the three mistaken constructions we ran, the two with one reliability for all intents lose to never asking and the one with reliability varying by intent does not. We do not know which feature drives this, since the random profile also differs in its erasure and wrong-reply mass.

### 5.6 Other corrections

A total-variation ball over reply channels gains about 0.002 more than the penalty on the (0.7, 0.2) and (0.5, 0.3) profiles at n of 10 and on (0.7, 0.2) at n of 50 in Table 3 (about 0.0000 on (0.5, 0.3) at n of 50), but costs two to four times as much on truthful and erasure profiles. Under common development harm budgets the two differ by at most 0.0009 and the sign changes, so we find no consistent winner. In confidently wrong forecasts no tested correction recovers more than 0.0015 of the available headroom. Appendix B gives the tables and a reliability-conditioned variant that did not hold up under a shared bias.

### 5.7 Sensitivity of the sign

The sign above depends on three design choices, which we varied on the ProductRecommendation tasks, crossing the map with the question cost and the deferral loss separately (Appendix C, Table C1). The assumed reliability of the continuation map (0.6 to 1.0, no misleading replies) changes nothing, because the action after each reply stays the same. A map matched to the full reply channel, a lower question cost and a higher deferral loss each change the sign. On (0.7, 0.2) plug-in loses to never asking at the paper settings (+0.0152 at n of 10, +0.0076 at n of 50) but beats it when the map is matched to the profile (−0.0063, −0.0091), when deferral costs 0.40 (−0.0460, −0.0496), and at n of 50 when a question costs 0.02 (−0.0025). On (0.5, 0.3) it stays at or above never asking except with a matched map at cost 0.02. On the random profile asking wins except at n of 10 with cost 0.10 (+0.0033) or deferral 0.15 (+0.0041). The loss pieces show why at (0.7, 0.2) and n of 10. Plug-in minus oracle is 0.01579 at the paper map and 0.00475 at the matched map, while the oracle's gain over never asking is 0.00056 and 0.01107. The reversal therefore comes from both less estimation loss and more value in asking. The oracle asks in 0.024 of task-draws at the paper map and 0.476 at the matched map. The matched map uses information a deployed system lacks, so it is a diagnostic. This analysis is exploratory and uses families seen before.

## 6 A small human check

We asked whether the simulated picture appears with real replies. This is a feasibility check with 48 tasks and two raters. It cannot show practical benefit or harm.

### 6.1 Design and denominators

**Units.** A task is one request with its intents. An item is one (task, intent, question) triple shown to a rater. The pack has 100 items from 48 tasks: 26 items from 12 development tasks and 74 items from 36 test tasks. Items from one task are not independent, so every interval below resamples the 48 tasks. Each controller evaluation uses one question per task (48 decisions).

**Selection.** We kept tasks whose intents a person can tell apart from the public text.

**Rating.** Each item shows the request, a hidden goal, one question and its options. The rater must pick the option they would give, even if none fits, and may also tick a separate "unsure / nothing fits well" box. "Unsure" is therefore a flag, not a missing reply. The unsure rates in Section 6.2 count ticked boxes. Every pick enters the evaluator channel in Section 6.4, whether or not the box was ticked, so the channel includes closest-option guesses. Two raters, both project members and not naive users, completed all 100 items. Rater accuracy below is agreement with the benchmark's reference reply, and is not a human error rate.

### 6.2 Agreement with the reference

| rater | accuracy, dev (26) | accuracy, test (74) | unsure, dev | unsure, test |
|---|---|---|---|---|
| A | 0.77 | 0.61 | 0.42 | 0.59 |
| B | 0.81 | 0.64 | 0.46 | 0.64 |

The raters agreed on 83 of 100 items (Cohen's kappa 0.67). Both disagreed with the reference on 3 of 26 development items and 22 of 74 test items (30 percent). We read all 22 as one auditor. In 19 the goal says nothing about the facet the question asks about, for example the goal "Don't like it. Change it" paired with a brand question. In 3 the reference contradicts the goal, and two of those are arguable. So the reference reply cannot be recovered from the stated goal on about a quarter of test items (19 of 74), and on 30 percent if the three contradictions are counted. The simulated "truthful" channel stays mathematically defined, but for those items it is not a reply a person could infer from the displayed goal. Part of what the simulated mistaken profiles model may therefore be label underdetermination, not user error.

### 6.3 Forecasters

We ran two local forecasters, Qwen2.5-1.5B-Instruct and Qwen2.5-3B-Instruct. Each gets five samples per intent from five paraphrased prompts (500 calls per model, no external service). Unparseable output counts as NULL.

| | 1.5B | 3B |
|---|---|---|
| unparseable samples | 23.2% | 0.8% |
| mean fraction of human replies equal to the forecast mode (100 items) | 0.665 [0.575, 0.750] | 0.795 [0.714, 0.866] |
| always choose option 0, same measure | 0.585 [0.480, 0.685] | 0.585 [0.480, 0.685] |
| forecast mode equals consensus, 83 agreed items | 0.70 [0.59, 0.79] | 0.855 [0.76, 0.93] |
| forecast mode equals reference | 0.56 [0.48, 0.64] | 0.66 [0.58, 0.74] |

Intervals are 95 percent, from resampling the 48 tasks with items kept together (`scripts/analyse_pack_intervals.py`). The first comparison is the one to read: it uses all 100 items and both raters' replies. The 83-item row is easier, because the raters agreed on those items. The 1.5B model is 0.080 above the position baseline, with an interval that includes zero ([−0.020, +0.182]). The 3B model is 0.210 above it ([+0.079, +0.350]). The label-free disagreement signal correlates weakly with the raters' unsure rate for the 3B model (Spearman 0.23 [0.04, 0.42], uncorrected) and not with rater disagreement or reference mismatch, so we do not treat it as a validated reliability estimate.

### 6.4 Controllers against human replies

The evaluator channel for each intent is the empirical distribution of the two raters' replies. The prior is uniform and the continuation map is the one used in Section 5. Parameters are frozen from the simulations: penalty 0.02, ball scale m = 0.1. The oracle uses the evaluator channel itself and is a diagnostic.

| forecaster | ask rate: plug-in / penalty / ball / oracle | plug-in loss | oracle minus plug-in |
|---|---|---|---|
| 3B | 0.19 / 0.19 / 0.19 / 0.19 | 0.2021 | -0.0156 [-0.031, -0.004] |
| 1.5B | 0.10 / 0.10 / 0.06 / 0.19 | 0.2188 | -0.0323 [-0.054, -0.013] |

Always-stop has loss 0.2240. The penalty changed no decision for either model. The ball changed the 1.5B result by +0.0031 [-0.003, 0.013], a slightly worse loss. Table 4 splits the plug-in's excess loss over the oracle by the kind of decision error.

| forecaster | tasks where both ask | unnecessary asks (plug-in asks, oracle stops) | missed asks (plug-in stops, oracle asks) | excess loss from unnecessary asks | excess loss from missed asks | total excess |
|---|---|---|---|---|---|---|
| 3B | 6 | 3 | 3 | +0.0031 | +0.0125 | +0.0156 |
| 1.5B | 3 | 2 | 6 | +0.0073 | +0.0250 | +0.0323 |

Table 4. Excess loss of the plug-in controller over the oracle, per task, summed over 48 tasks (`scripts/eval_pack_controller.py`). Tasks where both ask or both stop add no excess. The penalty row is identical.

Missed asks account for 80 percent of the 3B excess (0.0125 of 0.0156) and 77 percent of the 1.5B excess (0.0250 of 0.0323). A penalty only removes asks, so it cannot recover that part, and the 1.5B model under-asks (5 of 48 tasks against 9 for the oracle).

### 6.5 Reading

In aggregate, the 3B plug-in asked at the oracle's rate (9 of 48 tasks). The decisions still differed: it made 3 unnecessary and 3 missed asks. The frozen penalty changed neither kind, so on these tasks it did not separate the unnecessary asks from the correct ones. This is a null result that neither reproduces nor contradicts the simulated gains. The limits on what it can show (48 tasks, two project-member raters) are in Section 8.

On the 83 items where the raters agree, the 3B forecast mode matches their consensus on 0.855 of items, and the consensus matches the benchmark reference on 0.699. The paired difference is +0.157 [+0.048, +0.256]. This says the forecast tracks what these two raters answer better than the raters' consensus tracks the reference. We do not conclude that the reference is wrong: two project members cannot settle which reference is correct. We also do not compare the forecast with the reference on a common item set. The single-auditor reading in Section 6.2 is a separate observation about the goal text.

## 7 Discussion

The main result is about scale and sign, not about a correction. On the (0.7, 0.2) profile the oracle gains only 0.0006 to 0.0008 over never asking, and estimation noise turns that small gain into a loss of 0.0021 to 0.0254 for the plug-in rule at 5 to 200 samples. The penalty reduces the loss, and at 200 samples it is no longer distinguishable from never asking. Corrections that act on the ask risk can move a controller toward never asking, but cannot create value the reply channel does not hold under the specified continuation and losses. The sign itself is conditional: Section 5.7 shows it flips with the question cost, the deferral loss and a continuation map matched to the profile, so the result marks a condition under which asking is not worth its cost and does not show that over-asking is general. Under overstated reliability the penalty closed 7 to 87 percent of the gap, with large percentages only where headroom was small. It added loss when the forecast understated reliability and did not help in the confidently wrong forecasts we built. In the human check the order reversed: the 3B plug-in loss (0.2021) was below always-stop (0.2240).

What this adds is narrow. The penalty is a higher question cost, so on its own it is not new. Value-of-information rules already estimate reply likelihoods from sampled replies [@dong2026voi; @deng2026], and noisy inputs are known to inflate the value of the selected option [@smith2006]. That harmful asks shrink with n and vanish with the exact channel is expected. What we did not find in the work we read is a measurement of the resulting loss against never asking and of how much a correction recovers. Ours gives a sign (worse than never asking at every finite sample size through 200 on (0.7, 0.2); for the penalty, approximately equal (0.0000) on (0.5, 0.3) at 50 samples; the reverse on the random per-intent profile), a scale (0.002 to 0.025) and a boundary (the recovered share depends on headroom). The prior and the channel estimate are redrawn in each cell, so the results show a trend, not an estimated crossover. We do not show that any correction works in deployment.

The human check adds two points. The simulated over-asking did not appear with a 3B forecaster, and a matching aggregate ask rate hid three unnecessary and three missed asks. The benchmark's reference replies were also often not recoverable from the goal. We make no deployment recommendation, and we did not test how the best penalty depends on the question cost or the benchmark.

## 8 Limitations

The channels are stress tests, not models of people. We use one controlled adapter, on one benchmark and a second release of it, with a fixed continuation map. The intent set is disclosed, which differs from native benchmark use. Two project members were the human raters, and 48 tasks give no power for a practical-benefit claim. Only the Qwen2.5 family produced usable forecasts, so we do not claim model generality. Reliability-conditioned correction is unvalidated on real replies. The sensitivity analysis crossed the map with the question cost (deferral loss only at two maps) on one benchmark and is exploratory. Analysis rounds before the frozen evaluation reused families, and the gain and harm margins were set after inspecting results. The reference-reply audit used one auditor. Sequential multi-question clarification is left to future work.

## 9 Related work

(Citation keys refer to notes/draft_v1/refs_v1.bib; every reference is verified in notes/related_work_verified.md, levels A and B.)

Clarification for language-model agents has moved from ranking candidate questions to deciding when to ask. Early work asked clarifying questions in information-seeking dialogue [@aliannejadi2019] and on ambiguous open-domain questions [@min2020]. Rao and Daumé scored questions by the expected value of a perfect answer [@rao2018]. Later work builds benchmarks and training signals for when and what to ask. Some use information-gain or uncertainty rules [@sage2026; @deng2026; @cigask; @askbench]. Others add regret-based multi-turn evaluation [@regretbench] or persona-based multi-turn tests [@clarifymt]. Dong et al. frame the ask decision as value of information [@dong2026voi]. These methods do obtain reply likelihoods in practice. Dong et al. prompt a language model for the likelihood of each reply given each intent and average sampled replies [@dong2026voi]. Deng et al. estimate belief updates by Monte Carlo over replies from a strict user simulator, and note that the result depends on simulator quality [@deng2026]. Rao and Daumé learn an answer model from data [@rao2018]. In the parts we read, none reports how the error in these estimated reply probabilities changes the ask-or-stop decision. That is the question we study. We read Dong et al. and Deng et al. closely, Rao and Daumé and Suri et al. in part, and the others only through their abstracts, so this gap is a statement about what we found and not a claim that no one has examined it.

The ask-or-stop rule is a value-of-information calculation [@howard1966]. Choosing the largest of several noisy estimates inflates its apparent value, which Smith and Winkler call the optimizer's curse [@smith2006]. A penalty on the estimated gain and a worst-case ball over channels [@robustmdp] are two ways to correct it; we compare both.

Evaluations often replace the user with a language model [@davidson2023]. Mehri et al. study goal alignment in such simulators [@mehri2026], and Tang et al. benchmark how agents acquire decision-relevant information from human beings [@ask2decide]. Tang et al. report that, after an incorrect plan, human replies omit the correcting fact in 43 percent of cases against 7 percent for an uncalibrated simulated user [@ask2decide]. Our small human check adds that a benchmark's own reference reply can be unrecoverable from the stated goal.

## Appendix

Appendix A (`appendix_reproducibility.md`): seeds, grids, splits, ledger and the map from results to scripts. Appendix C (`appendix_sensitivity.md`): sensitivity of the sign to the continuation map, question cost and deferral loss. Appendix B (`appendix_corrections.md`): total-variation ball comparison and the boundaries of reliability-conditioned corrections.
