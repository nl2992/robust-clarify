# Over-asking from estimated reply channels: a decision analysis of one-question clarification

(Draft 1, 2026-12-04. Numbers trace to notes/round*_results.md and notes/human_reply_results.md. Citations use pandoc keys from notes/draft_v1/refs_v1.bib.)

## Abstract

An assistant that can ask one clarifying question must decide whether asking is worth its cost. A common rule compares the expected loss of acting now with the expected loss after the reply. That rule needs the probability of each reply given each possible intent. In practice the channel must be estimated, for example from a few sampled model replies. We study what this estimation step does to the ask-or-stop decision in a controlled one-question setting built from RegretBench. We separate two sources of error. With finite-sample estimation alone, the plug-in rule asks unnecessarily in 484 of every 1,000 simulated task-draws on a mistaken-reply profile at ten sampled channel replies per intent. That falls to 113 per 1,000 at 200 samples and to none with the exact channel. A forecast that overstates reliability by 0.1 to 0.2 produces larger losses. A constant penalty of 0.02 on the estimated ask risk closes 18 to 86 percent of the gap to the oracle under sampling error. When the forecast overstates reliability, the share it closes ranges from 7 to 87 percent across profiles. The high shares occur only where the oracle's headroom is small: the absolute gain stays between 0.0009 and 0.0112, while headroom reaches 0.124. It costs at most 0.0002 on reliable replies. On 3,407 records of a second release of the same benchmark, with parameters frozen in advance, it lowers loss by 0.0035 and 0.0046 on one mistaken profile. On the simulated mistaken-reply profiles, never asking has lower loss than the plug-in rule and the penalty at 5 to 50 samples per intent. At 200 samples the penalty is statistically indistinguishable from never asking, and with the exact channel the plug-in rule is 0.0006 better. A total-variation ball gives no consistent gain over the penalty under common development harm budgets. In a small check with two raters and a local 3B forecaster, the penalty changed no decision, and one auditor judged 19 of 74 selected test items underspecified.

## 1 Introduction

Clarification questions cost the user time, so an assistant should ask only when the answer is likely to change what it does. Value-of-information rules formalise this. They compare the risk of acting on the current belief with the expected risk after one reply, plus the cost of the question [@howard1966; @rao2018; @dong2026voi]. Recent work builds benchmarks and training methods for deciding when to ask [@sage2026; @deng2026; @cigask; @askbench].

The rule has an input that is easy to overlook. It needs a reply channel: the probability that a user with intent θ answers question q with reply y. We estimate this channel from sampled replies. With a handful of samples per intent, the estimated gain from asking is noisy. Two things can then go wrong. Sampling error makes the estimate noisy even when it is centred on the truth. A systematic mismatch makes the forecast wrong on average, for example by overstating how reliable users are.

We isolate this estimation step. We fix the belief, the continuation after each reply, and the loss, and vary only the channel the controller sees. This lets us measure how often the plug-in rule asks when it should not, how much loss that costs, and what a simple correction recovers. The study makes five points.

1. Under finite-sample estimation alone, the plug-in rule over-asks, and the excess falls with the sample size and vanishes with the exact channel (Section 5.2).
2. A forecast that overstates reliability causes larger losses on the profiles with headroom. The share of the gap the penalty closes ranges from 7 to 87 percent, but its absolute gain is at most 0.0112 (Section 5.3).
3. A constant penalty on the estimated ask risk recovers part of the avoidable loss from sampling error, at a cost of at most 0.0002 on reliable replies. On a second release of the same benchmark, with parameters frozen in advance, it lowers loss by 0.0035 and 0.0046 on one mistaken profile (Section 5.5). On the simulated mistaken profiles, never asking has lower loss than the plug-in rule and the penalty at 5 to 50 samples per intent. At 200 samples the penalty is indistinguishable from never asking, and with the exact channel the plug-in rule is slightly better (Sections 5.1 and 5.2).
4. A total-variation ball over reply channels adds no consistent gain under common development harm budgets, and neither method helped in the confidently wrong forecasts we constructed (Sections 5.6 and 5.7).
5. A small human check does not reproduce the gain. With a 3B local forecaster and two raters, the penalty changed no decision. One auditor judged 19 of 74 selected test items underspecified: the stated goal does not determine the benchmark's reference reply (Section 6).

Figure 1 shows where each error enters the decision. We present this as an exploratory analysis. Parameters were chosen on development families and one evaluation on fresh families was frozen in advance. We report the configurations discussed in the text and tables, and list seeds, grids and repetitions in Appendix A; we do not claim a complete inventory of every run.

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

On ProductRecommendation, the experiments use the 176 of the 289 tasks that have at least two questions (development 94 tasks in 93 families, test 82 in 77; Appendix A.4). Splits group by source task family. Development families set the penalty and radius. The remaining families are used for evaluation. We report which results come from families that were reused across analysis rounds and which come from the single frozen evaluation.

## 4 Simulated reply channels

Real reply behaviour is not available at scale, so we simulate channels as stress tests. Each reply is truthful with probability ρ, misleading with probability μ spread over the other values, and empty otherwise. Our profiles are truthful (1.0, 0), an erasure profile (0.75, 0) and two mistaken profiles (0.7, 0.2) and (0.5, 0.3). A fifth profile draws a different truthful probability for every intent from a uniform distribution on 0.4 to 1.0 and puts the rest on one random wrong value. The controller sees an estimate built from n sampled replies per intent, with n of 10 or 50. The true channel is used only for scoring.

These channels are not models of people. They show how the controllers behave when replies are less reliable than the estimate, which is the case we want to understand.

## 5 Results on simulated channels

### 5.1 Headroom and the always-stop baseline

The oracle lowers loss relative to the plug-in rule only when replies are mistaken. On the (0.7, 0.2) profile of the OpenDomainQA records its gain in the frozen four-draw evaluation (Section 5.5) is 0.0168 at n of 10 and 0.0088 at n of 50. On truthful and erasure profiles the gain is at most 0.0002. We use 0.003 as a decision-relevant gain and 0.005 as a harm limit, and we chose both after seeing results.

Absolute losses give a second reference point. They come from a separate two-draw run with a different seed, so the oracle gains implied below (0.0173 and 0.0088) and the penalty reductions (0.0037 and 0.0045) differ slightly from the frozen figures in Table 3 (0.0035 and 0.0046). Asking is worth its cost when replies are truthful (loss 0.053 against 0.230 for never asking). On the mistaken profiles it is not. At n of 10 on the (0.7, 0.2) profile the plug-in loss is 0.2461, the penalty loss 0.2424, the oracle loss 0.2288 and the always-stop loss 0.2290. The oracle ends up asking almost never, so it is within 0.0003 of always-stop, and both controllers are worse than always-stop. The pattern holds at n of 50 (0.2383, 0.2338, 0.2295, 0.2298). On the ProductRecommendation tasks of Table 1, always-stop beats the plug-in rule and the penalty at n of 5, 10 and 50 (Table 1b). At n of 200 the penalty is 0.0004 below always-stop with an interval that includes zero, and with the exact channel the plug-in rule and the penalty are 0.0006 below always-stop. Gains below are reductions of a loss that a trivial policy avoids in these profiles. The practical value of the correction therefore depends on whether such profiles occur where never asking is not an option.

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

The share of the gap closed varies from 7 to 87 percent and tracks the size of the headroom. Where the shift leaves the forecast asking rarely (0.1 on the (0.5, 0.3) profile: 0.021 asked exact, 0.125 at n of 50), headroom is 0.0010 and 0.0175 and the penalty closes 87 and 64 percent. Where the shift makes the forecast ask often, headroom is 0.024 to 0.124 and the penalty closes 7 to 13 percent. The absolute gain stays between 0.0009 and 0.0112 in every row, so a large percentage can come with a negligible gain. The losses in the large-headroom rows are larger than those from sampling error, up to 0.3406 against 0.2164 for never asking. When the forecast understates reliability, the plug-in rule misses asks and the penalty adds loss. These statements describe the profiles and shifts we ran. We do not claim a general rule for when a constant penalty recovers a mismatch.

### 5.4 Where the extra asks come from

On the (0.7, 0.2) profile of OpenDomainQA at n of 10, the plug-in controller asks in 522 of every 1,000 record-draws (3,407 records, two draws each), and in 516 of them asking has a true risk above stopping. The penalty flips 94.8 asks to stops per 1,000 record-draws. Of those, 93.9 avoid a harmful ask, for a gain of 3.74 per 1,000, and 0.9 suppress a useful ask, for a loss of 0.02 per 1,000. With the exact channel the plug-in controller asks in 10 per 1,000 and none are unnecessary.

The flipped asks are marginal. Their estimated advantage averages +0.011 and their true advantage is negative, from −0.026 to −0.154 depending on the profile. A penalty of 0.02 sits above the estimated advantage of most of these cases, which is why a constant works. The pattern resembles the optimizer's curse [@smith2006], although we do not isolate selection across questions. The penalty is equivalent to raising the question cost from 0.05 to 0.07.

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

The penalty gains on the (0.7, 0.2) profile are 21 and 52 percent of the oracle gain at the two sample sizes. On the random profile the gain is smaller, and at n of 50 it is zero where the oracle itself gains only 0.0023. In the configurations of Section 5.1 the resulting loss is still above that of never asking.

### 5.6 Penalty or total-variation ball

The ball gains about 0.002 more than the penalty on mistaken profiles in Table 3. It also costs two to four times as much on truthful and erasure profiles. At n of 50 it is worse than the plug-in rule on the random profile. We then gave both methods the same development-set harm budget. The difference between ball and penalty is at most 0.0009 in absolute size. It changes sign across harm budgets: at n of 10 the ball is better at a budget of 0.0005 and the penalty is better at 0.0025. Table 4 gives the selected settings, the realised loss increase on test families, and the paired differences.

| n | dev harm budget | λ / m selected | realised dev harm, penalty / ball | truthful, penalty / ball | erasure 25, penalty / ball | (0.7, 0.2) gain, penalty / ball | ball minus penalty, (0.7, 0.2) | ball minus penalty, (0.5, 0.3) |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.0005 | 0.02 / 0.075 | 0.0003 / 0.0004 | +0.0002 / +0.0001 | +0.0003 / +0.0002 | −0.0028 / −0.0037 | −0.0009 [−0.0017, −0.0003] | −0.0005 [−0.0014, +0.0000] |
| 10 | 0.001 | 0.03 / 0.1 | 0.0008 / 0.0006 | +0.0003 / +0.0002 | +0.0005 / +0.0004 | −0.0050 / −0.0050 | −0.0000 [−0.0002, +0.0002] | +0.0003 [+0.0000, +0.0010] |
| 10 | 0.0025 | 0.05 / 0.15 | 0.0023 / 0.0016 | +0.0015 / +0.0011 | +0.0020 / +0.0016 | −0.0069 / −0.0065 | +0.0005 [+0.0001, +0.0009] | +0.0005 [+0.0000, +0.0014] |
| 50 | 0.0005 | 0.02 / 0.15 | 0.0002 / 0.0003 | +0.0001 / +0.0001 | +0.0003 / +0.0002 | −0.0045 / −0.0045 | −0.0000 [−0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| 50 | 0.001 | 0.03 / 0.25 | 0.0008 / 0.0007 | +0.0005 / +0.0005 | +0.0008 / +0.0009 | −0.0057 / −0.0062 | −0.0005 [−0.0009, −0.0001] | +0.0000 [+0.0000, +0.0000] |
| 50 | 0.0025 | 0.05 / 0.35 | 0.0021 / 0.0015 | +0.0013 / +0.0011 | +0.0019 / +0.0015 | −0.0075 / −0.0076 | −0.0001 [−0.0003, +0.0000] | +0.0000 [+0.0000, +0.0000] |

Table 4. Comparison under common development harm budgets (`scripts/precheck_round11.py`). Each method's setting is chosen on development families as the one with the lowest summed loss on (0.7, 0.2) and (0.5, 0.3) among settings whose larger development loss increase on the truthful and erasure 25 profiles is within the budget. The realised development harm of the two selected settings differs, so this is not a comparison at identical harm. The remaining columns are realised on test families, with family-bootstrap intervals (B of 800). The gain columns are loss changes relative to the plug-in rule (negative is better); a negative ball-minus-penalty difference favours the ball. Test families were also inspected in earlier rounds, so these are not fresh-family results.

We therefore find no consistent winner across the tested budgets, although some individual differences are nonzero. We do not claim equivalence, and we do not claim comparison at identical realised harm. In the shifted-forecast runs of Section 5.3 the ball has radius zero for the exact channel, so it is not comparable there.

### 5.7 Where the correction fails

Three boundaries limit the result.

First, in the confidently wrong forecasts we constructed, headroom remains that no tested correction recovers. When the forecast places all mass on one wrong reply, the oracle gain is 0.162 on truthful replies and 0.110 on erasure, and the penalty and ball change nothing. When the forecast overstates reliability, the oracle gain is 0.0415 on the mistaken profile and the corrections recover at most 0.0015.

Second, correcting by an estimate of reliability did not hold up. A correction scaled by a reliability estimate that uses true labels beat a frozen penalty on unseen channels. We then shifted every estimate by a bias shared within a task family, with standard deviation 0.1. Its harm on truthful replies reached +0.0058 (interval +0.0025 to +0.0091). A label-free proxy built from forecast spread was inert: tuning set the correction to zero.

Third, gains are channel-specific. Where oracle headroom is near zero, as on the (0.5, 0.3) profile at n of 50, no controller gains.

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
| forecast mode equals consensus, 83 agreed items | 0.70 [0.59, 0.80] | 0.855 [0.76, 0.93] |
| forecast mode equals reference | 0.56 [0.48, 0.64] | 0.66 [0.58, 0.74] |

Intervals are 95 percent, from resampling the 48 tasks with items kept together (`scripts/analyse_pack_intervals.py`). The first comparison is the one to read: it uses all 100 items and both raters' replies. The 83-item row is easier, because the raters agreed on those items. The 1.5B model is 0.080 above the position baseline, with an interval that includes zero ([−0.020, +0.182]). The 3B model is 0.210 above it ([+0.079, +0.350]). The label-free disagreement signal correlates weakly with the raters' unsure rate for the 3B model (Spearman 0.23 [0.04, 0.42], one of three comparisons, uncorrected) and not with rater disagreement (0.13 [−0.08, 0.33]) or reference mismatch (0.14 [−0.03, 0.32]). We do not treat it as a validated estimate of reply reliability.

### 6.4 Controllers against human replies

The evaluator channel for each intent is the empirical distribution of the two raters' replies. The prior is uniform and the continuation map is the one used in Section 5. Parameters are frozen from the simulations: penalty 0.02, ball scale m = 0.1. The oracle uses the evaluator channel itself and is a diagnostic.

| forecaster | ask rate: plug-in / penalty / ball / oracle | plug-in loss | oracle minus plug-in |
|---|---|---|---|
| 3B | 0.19 / 0.19 / 0.19 / 0.19 | 0.2021 | -0.0156 [-0.031, -0.004] |
| 1.5B | 0.10 / 0.10 / 0.06 / 0.19 | 0.2188 | -0.0323 [-0.054, -0.013] |

Always-stop has loss 0.2240. The penalty changed no decision for either model. The ball changed the 1.5B result by +0.0031 [-0.003, 0.013], a slightly worse loss. Table 5 splits the plug-in's excess loss over the oracle by the kind of decision error.

| forecaster | tasks where both ask | unnecessary asks (plug-in asks, oracle stops) | missed asks (plug-in stops, oracle asks) | excess loss from unnecessary asks | excess loss from missed asks | total excess |
|---|---|---|---|---|---|---|
| 3B | 6 | 3 | 3 | +0.0031 | +0.0125 | +0.0156 |
| 1.5B | 3 | 2 | 6 | +0.0073 | +0.0250 | +0.0323 |

Table 5. Excess loss of the plug-in controller over the oracle, per task, summed over 48 tasks (`scripts/eval_pack_controller.py`). Tasks where both ask or both stop add no excess. The penalty row is identical.

Missed asks account for 80 percent of the 3B excess (0.0125 of 0.0156) and 77 percent of the 1.5B excess (0.0250 of 0.0323). A penalty only removes asks, so it cannot recover that part, and the 1.5B model under-asks (5 of 48 tasks against 9 for the oracle).

### 6.5 Reading

In aggregate, the 3B plug-in asked at the oracle's rate (9 of 48 tasks). The decisions still differed: it made 3 unnecessary and 3 missed asks. The frozen penalty changed neither kind, so on these tasks it did not separate the unnecessary asks from the correct ones. This is a null result that neither reproduces nor contradicts the simulated gains. The limits on what it can show (48 tasks, two project-member raters) are in Section 8.

The 3B forecast mode agrees more closely with the raters' consensus (0.855 on the 83 agreed items) than with the benchmark reference (0.66), and the raters' own consensus matches the reference on 0.70 of those items. The comparison that supports this is on the 83 agreed items: model-consensus agreement (0.855) minus consensus-reference agreement (0.699) is +0.157 [+0.048, +0.256]. We do not conclude that the reference is wrong: two project members cannot settle which reference is correct. The single-auditor reading in Section 6.2 is a separate observation about the goal text.

## 7 Discussion

In our simulations a constant penalty helped when sampling error inflated the estimated value of asking. When the forecast overstated reliability it closed 7 to 87 percent of the gap, with an absolute gain of at most 0.0112 and large percentages only where headroom was small. It added loss when the forecast understated reliability, and it did not help in the confidently wrong forecasts we built. On the simulated mistaken profiles, never asking beat the plug-in rule and the penalty at 5 to 50 samples, and the order reversed or became indistinguishable at 200 samples and with the exact channel. In the human check the order reversed: the 3B plug-in loss (0.2021) was below always-stop (0.2240). These statements hold for the configurations we ran.

What this adds is narrow. The penalty is a higher question cost, so on its own it is not new. Value-of-information rules already estimate reply likelihoods from sampled replies [@dong2026voi; @deng2026], and noisy inputs are known to inflate the value of the selected option, as in the optimizer's curse [@smith2006]. What we did not find in the parts of that work we read is a measurement of how this estimation error moves the ask-or-stop decision. We add three things for the one-question ask-or-stop decision. First, a controlled separation of sampling error from systematic mismatch, with an exact-channel endpoint. Harmful asks shrink with n and vanish with the exact channel, which is expected. The less obvious part is the absolute scale: the penalty's gain is at most 0.0112 in every shifted configuration, and its recovered share depends on the headroom. Second, a report of absolute losses, which shows that on the simulated mistaken profiles never asking beats the plug-in rule and, at small n, the penalty, so a gain over plug-in is not evidence of usefulness. Third, a human check in which the simulated over-asking did not appear and the reference replies were often not recoverable from the goal. We do not show that any correction works in deployment.

The human check points the same way. The 3B plug-in controller already asked at the oracle's rate, and the penalty changed no decision, while three unnecessary and three missed asks remained. A matching aggregate ask rate therefore does not show correct decisions.

We make no deployment recommendation. We did not test how the best penalty depends on the question cost, the sample size or the benchmark, and the human check is too small to show practical benefit.

The result is narrow on purpose. The continuation map is fixed, the setting has one question, the channels are simulated, and the human check is small.

## 8 Limitations

The channels are stress tests, not models of people. We use one controlled adapter, on one benchmark and a second release of it, with a fixed continuation map. The intent set is disclosed, which differs from native benchmark use. Two project members were the human raters, and 48 tasks give no power for a practical-benefit claim. Only the Qwen2.5 family produced usable forecasts, so we do not claim model generality. Reliability-conditioned correction is unvalidated on real replies. Analysis rounds before the frozen evaluation reused families, and the gain and harm margins were set after inspecting results. The reference-reply audit used one auditor. Sequential multi-question clarification is left to future work.

## 9 Related work

(Citation keys refer to notes/draft_v1/refs_v1.bib; every reference is verified in notes/related_work_verified.md, levels A and B.)

Clarification for language-model agents has moved from ranking candidate questions to deciding when to ask. Early work asked clarifying questions in information-seeking dialogue [@aliannejadi2019] and on ambiguous open-domain questions [@min2020]. Rao and Daumé scored questions by the expected value of a perfect answer [@rao2018]. Later work builds benchmarks and training signals for when and what to ask. Some use information-gain or uncertainty rules [@sage2026; @deng2026; @cigask; @askbench]. Others add regret-based multi-turn evaluation [@regretbench] or persona-based multi-turn tests [@clarifymt]. Dong et al. frame the ask decision as value of information [@dong2026voi]. These methods do obtain reply likelihoods in practice. Dong et al. prompt a language model for the likelihood of each reply given each intent and average sampled replies [@dong2026voi]. Deng et al. estimate belief updates by Monte Carlo over replies from a strict user simulator, and note that the result depends on simulator quality [@deng2026]. Rao and Daumé learn an answer model from data [@rao2018]. In the parts we read, none reports how the error in these estimated reply probabilities changes the ask-or-stop decision. That is the question we study. We read Dong et al. and Deng et al. closely, Rao and Daumé and Suri et al. in part, and the others only through their abstracts, so this gap is a statement about what we found and not a claim that no one has examined it.

The ask-or-stop rule is a value-of-information calculation [@howard1966]. Choosing the largest of several noisy estimates inflates its apparent value, which Smith and Winkler call the optimizer's curse [@smith2006]. A penalty on the estimated gain and a worst-case ball over channels [@robustmdp] are two ways to correct it; we compare both.

Evaluations often replace the user with a language model [@davidson2023]. Mehri et al. study goal alignment in such simulators [@mehri2026], and Tang et al. benchmark how agents acquire decision-relevant information from human beings [@ask2decide]. Tang et al. report that, after an incorrect plan, human replies omit the correcting fact in 43 percent of cases against 7 percent for an uncalibrated simulated user [@ask2decide]. Our small human check adds that a benchmark's own reference reply can be unrecoverable from the stated goal.

## Appendix

Reproducibility details (seeds, grids, splits, ledger) are in `appendix_reproducibility.md`.
