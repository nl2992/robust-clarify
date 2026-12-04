# Over-asking from estimated reply channels: a decision analysis of one-question clarification

(Draft 1, 2026-12-04. Numbers trace to notes/round*_results.md and notes/human_reply_results.md. Citations use pandoc keys from notes/draft_v1/refs_v1.bib.)

## Abstract

An assistant that can ask one clarifying question must decide whether asking is worth its cost. A common rule compares the expected loss of acting now with the expected loss after the reply. That rule needs the probability of each reply given each possible intent. We estimate this channel from a few sampled model replies. We study what this estimation step does to the ask-or-stop decision in a controlled one-question setting built from RegretBench. On a simulated profile where true replies are less reliable than the channel the controller assumes, the plug-in rule asks in 522 of 1,000 simulated cases at ten samples per intent. In 516 of them the ask is unnecessary. With the exact channel it asks in 10 and none are unnecessary. A constant penalty of 0.02 on the estimated ask risk lowers loss by 0.0035 and 0.0046 on one mistaken-reply profile at the two sample sizes, which is 21 and 52 percent of the oracle gain. This was measured on 3,407 records of a second release of the same benchmark, with parameters frozen in advance. The cost on reliable replies was at most 0.0002. A total-variation ball gives no consistent gain over the penalty at equal harm. Neither correction helps when forecasts are confidently wrong. In a small check with two raters and a local 3B forecaster, the penalty changed no decision. We report the setting, the failure boundaries, and an audit in which one auditor judged 19 of 74 selected test items underspecified.

## 1 Introduction

Clarification questions cost the user time, so an assistant should ask only when the answer is likely to change what it does. Value-of-information rules formalise this. They compare the risk of acting on the current belief with the expected risk after one reply, plus the cost of the question [@howard1966; @rao2018; @dong2026voi]. Recent work builds benchmarks and training methods for deciding when to ask [@sage2026; @deng2026; @cigask; @askbench].

The rule has an input that is easy to overlook. It needs a reply channel: the probability that a user with intent θ answers question q with reply y. We estimate this channel from sampled replies. With a handful of samples per intent, the estimated gain from asking is noisy. Noise can produce both unnecessary and missed asks, and in the profiles we simulate the unnecessary asks dominate.

We isolate this estimation step. We fix the belief, the continuation after each reply, and the loss, and vary only the channel the controller sees. This lets us measure how often the plug-in rule asks when it should not, how much loss that costs, and what a simple correction recovers. The study makes four points.

1. The plug-in rule over-asks when true replies are less reliable than the forecast. At ten samples per intent it makes 516 unnecessary asks per 1,000 cases on a mistaken-reply channel, against zero with the exact channel (Section 5.2).
2. A constant penalty on the estimated ask risk recovers part of the avoidable loss in the tested channels. On a second release of the same benchmark, with parameters frozen in advance, it lowers loss by 0.0035 and 0.0046 on one mistaken profile (21 and 52 percent of the oracle gain) and costs at most 0.0002 on reliable replies (Section 5.3).
3. A total-variation ball over reply channels adds no consistent gain at equal harm, and neither method helped in the confidently wrong forecasts we constructed (Sections 5.4 and 5.5).
4. A small human check does not reproduce the gain. With a 3B local forecaster and two raters, the penalty changed no decision. The check also shows that one auditor judged 19 of 74 selected test items to be underspecified: the stated goal does not determine the benchmark's reference reply (Section 6).

We present this as an exploratory analysis. Parameters were chosen on development families, one evaluation on fresh families was frozen in advance, and all configurations we ran are reported.

## 2 Setting

A task has a set of possible intents, a prior over them, a set of executable actions plus a deferral action, and up to three clarification questions. Acting with the wrong action costs 1. Deferral costs 0.25. Each question costs 0.05. A question partitions the intents into two to four reply values.

The controller chooses between stopping and asking one question. Stopping takes the best action under the prior, or defers. Asking question q yields a reply y, after which a fixed continuation map μ picks an action. The ask risk is the question cost plus the expected loss of that continuation, averaged over intents and replies under the controller's channel. The controller asks only if the lowest ask risk is strictly below the stop risk. Ties go to stop.

We compare four controllers that differ only in the channel used to score asking. The plug-in controller uses the estimated channel directly. The penalty controller adds a constant to every ask risk. The total-variation controller scores each ask under the worst channel within a total-variation ball around the estimate, with radius m over the square root of the sample size. The oracle controller uses the true channel and is a diagnostic only. Scoring against the worst channel in a ball follows robust control with uncertain transition matrices [@robustmdp].

The belief, loss, continuation map and question labels are public in this controlled setting. Labels and true channels belong to the evaluator. A guard rejects any policy input that carries evaluator-side fields.

## 3 Data

The primary source is the RegretBench ProductRecommendation release [@regretbench], with 377 clarification graphs. We keep 289 that have two to eight intents, at most three questions, and facets that identify the intent. We choose one representative item per intent as the action. This modification discloses the intent set to the controller, so our results do not describe native RegretBench performance.

For a check on fresh tasks we use the OpenDomainQA release of the same benchmark, whose records derive from AmbigDocs [@lee2024ambigdocs] and a CondAmbigQA-related source [@li2025condambigqa]. Of 6,286 records, 3,407 meet the same conditions. Parameters were never tuned on these records.

Splits group by source task family. Development families set the penalty and radius. The remaining families are used for evaluation. We report which results come from families that were reused across analysis rounds and which come from the single frozen evaluation.

## 4 Simulated reply channels

Real reply behaviour is not available at scale, so we simulate channels as stress tests. Each reply is truthful with probability ρ, misleading with probability μ spread over the other values, and empty otherwise. Our profiles are truthful (1.0, 0), an erasure profile (0.75, 0) and two mistaken profiles (0.7, 0.2) and (0.5, 0.3). A fifth profile draws a different truthful probability for every intent from a uniform distribution on 0.4 to 1.0 and puts the rest on one random wrong value. The controller sees an estimate built from n sampled replies per intent, with n of 10 or 50. The true channel is used only for scoring.

These channels are not models of people. They show how the controllers behave when replies are less reliable than the estimate, which is the case we want to understand.

## 5 Results on simulated channels

### 5.1 Headroom

The oracle lowers loss relative to the plug-in rule only when replies are mistaken. On the (0.7, 0.2) profile its gain is 0.0168 at n of 10 and 0.0088 at n of 50 on OpenDomainQA. On truthful and erasure profiles the gain is at most 0.0002. A gate of 0.02 would therefore be unreachable for any controller; we use 0.003 as a decision-relevant gain and 0.005 as a harm limit, and we chose both after seeing results.

### 5.2 Where the extra asks come from

On the (0.7, 0.2) profile at n of 10, the plug-in controller asks in 522 of 1,000 cases, and in 516 of them asking has a true risk above stopping. The penalty flips 94.8 asks to stops per 1,000 cases. Of those, 93.9 avoid a harmful ask, for a gain of 3.74 per 1,000, and 0.9 suppress a useful ask, for a loss of 0.02 per 1,000. With the exact channel the plug-in controller asks in 10 cases and none are unnecessary.

Because the exact channel cannot over-ask by construction, this contrast does not by itself separate sampling noise from forecast mismatch. In these constructions the forecast is an empirical sample of the same true channel, so the excess is attributed to finite-sample estimation. It does not separate bias from variance.

The pattern resembles the optimizer's curse [@smith2006], although we do not isolate selection across questions. The flipped asks are marginal. Their estimated advantage averages +0.011 and their true advantage is negative, from −0.026 to −0.154 depending on the profile. A penalty of 0.02 sits above the estimated advantage of most of these cases, which is why a constant works.

The penalty is equivalent to raising the question cost from 0.05 to 0.07. Its value is that it identifies a rule that works without knowing the true channel, and the analysis says when it works.

### 5.3 Frozen evaluation on fresh families

We froze λ of 0.02 and a radius m of 0.1 at n of 10 and 0.25 at n of 50 from development families, then ran once on the 3,407 OpenDomainQA records. Table 1 gives the loss change relative to the plug-in controller; negative is better.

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

Table 1. Loss change relative to the plug-in controller on 3,407 fresh records. Intervals resample records; they do not reflect variation across datasets.

The penalty gains on the mistaken profile are 21 and 52 percent of the oracle gain at the two sample sizes. On the random profile the gain is smaller, and at n of 50 it is zero where the oracle itself gains only 0.0023.

### 5.4 Penalty or total-variation ball

The ball gains about 0.002 more than the penalty on mistaken profiles in Table 1. It also costs two to four times as much on truthful and erasure profiles. At n of 50 it is worse than the plug-in rule on the random profile. We then matched both on development-set harm. The difference between ball and penalty is at most 0.0009 in absolute size. It changes sign across harm budgets: at n of 10 the ball is better at a budget of 0.0005 and the penalty is better at 0.0025. We therefore report no consistent advantage for the ball. We do not claim equivalence.

### 5.5 Where the correction fails

Three boundaries limit the result.

First, in the confidently wrong forecasts we constructed, headroom remains that no tested correction recovers. When the forecast places all mass on one wrong reply, the oracle gain is 0.162 on truthful replies and 0.110 on erasure, and the penalty and ball change nothing. When the forecast overstates reliability, the oracle gain is 0.0415 on the mistaken profile and the corrections recover at most 0.0015.

Second, correcting by an estimate of reliability did not hold up. A correction scaled by a reliability estimate that uses true labels beat a frozen penalty on unseen channels. We then shifted every estimate by a bias shared within a task family, with standard deviation 0.1. Its harm on truthful replies reached +0.0058 (interval +0.0025 to +0.0091). A label-free proxy built from forecast spread was inert: tuning set the correction to zero.

Third, gains are channel-specific. Where oracle headroom is near zero, as on the (0.5, 0.3) profile at n of 50, no controller gains.

## 6 A small human check

We asked whether the simulated picture matches real replies. We built 100 items from 48 tasks (12 development, 36 test) whose intents a person can tell apart. Each item gives the request, a hidden goal, a question and its options, and asks the rater to pick the reply they would give. Two raters, both project members, completed all items.

The raters agreed on 83 items (Cohen's kappa 0.67) and were unsure on 42 to 64 percent of items. They matched the benchmark's reference reply on 0.61 to 0.64 of test items. On 22 of 74 test items, both raters disagreed with the reference. We read all 22. In 19 the goal says nothing about the facet the question asks about, such as the goal "Don't like it. Change it" paired with a brand question. In three the reference contradicts the goal. So for about a quarter of test items the benchmark's reference reply cannot be recovered from the stated goal. This also means that the "truthful" reply in our simulations is not well defined for those items.

We then ran two local forecasters, Qwen2.5-1.5B-Instruct and Qwen2.5-3B-Instruct, with five samples per intent from five paraphrased prompts (500 calls each, no external service). The 3B forecaster produced unparseable output on 0.8 percent of samples, the 1.5B model on 23.2 percent. The 3B model's most likely reply equals the individual human reply on 0.795 of items. Always choosing the first option reaches 0.585. On the 83 items where the raters agreed, it equals their consensus on 0.855.

We scored the controllers against the raters' replies as the evaluator channel. With the 3B forecaster, the plug-in controller asked in 19 percent of tasks, the same rate as the oracle. The penalty and ball changed no decision. The plug-in controller still made 3 unnecessary and 3 missed asks against the oracle, and the remaining headroom of 0.0156 is mostly missed asks, which a penalty cannot fix. The 1.5B plug-in controller asked in 10 percent of tasks against 0.19 for the oracle, so its error is under-asking, and the ball made it slightly worse.

We read this as a feasibility check and as a warning about the adapter. With 48 tasks, two raters and project members as users, it cannot show practical benefit or harm. It says the simulated over-asking did not appear when a reasonable local forecaster met human replies.

## 7 Discussion

In our simulations a constant penalty helped when sampling error inflated the estimated value of asking under channels less reliable than assumed. It changed little where the estimate and the true channel agreed, and it did not help in the confidently wrong forecasts we built. These statements hold for the configurations we ran.

The human check points the same way. The 3B plug-in controller already asked at the oracle's rate, and the penalty changed no decision, while three unnecessary and three missed asks remained. A matching aggregate ask rate therefore does not show correct decisions.

We make no deployment recommendation. We did not test how the best penalty depends on the question cost, the sample size or the benchmark, and the human check is too small to show practical benefit.

The result is narrow on purpose. The continuation map is fixed, the setting has one question, the channels are simulated, and the human check is small.

## 8 Limitations

The channels are stress tests, not models of people. We use one controlled adapter and one transfer dataset, with a fixed continuation map. The intent set is disclosed, which differs from native benchmark use. Two project members were the human raters, and 48 tasks give no power for a practical-benefit claim. Only the Qwen2.5 family produced usable forecasts, so we do not claim model generality. Reliability-conditioned correction is unvalidated on real replies. Analysis rounds before the frozen evaluation reused families, and the gain and harm margins were set after inspecting results. The reference-reply audit used one auditor. Sequential multi-question clarification is left to future work.

## 9 Related work

(Citation keys refer to notes/draft_v1/refs_v1.bib; every reference is verified in notes/related_work_verified.md, levels A and B.)

Clarification for language-model agents has moved from ranking candidate questions to deciding when to ask. Early work asked clarifying questions in information-seeking dialogue [@aliannejadi2019] and on ambiguous open-domain questions [@min2020]. Rao and Daumé scored questions by the expected value of a perfect answer [@rao2018]. Later work builds benchmarks and training signals for when and what to ask. Some use information-gain or uncertainty rules [@sage2026; @deng2026; @cigask; @askbench]. Others add regret-based multi-turn evaluation [@regretbench] or persona-based multi-turn tests [@clarifymt]. Dong et al. frame the ask decision as value of information [@dong2026voi]. These methods take the reply model as given. We study what happens when the reply model is itself estimated from a few samples.

The ask-or-stop rule is a value-of-information calculation [@howard1966]. Choosing the largest of several noisy estimates inflates its apparent value, which Smith and Winkler call the optimizer's curse [@smith2006]. A penalty on the estimated gain and a worst-case ball over channels [@robustmdp] are two ways to correct it; we compare both.

Evaluations often replace the user with a language model [@davidson2023]. Mehri et al. study goal alignment in such simulators [@mehri2026], and Tang et al. benchmark how agents acquire decision-relevant information from human beings [@ask2decide]. Our small human check adds that a benchmark's own reference reply can be unrecoverable from the stated goal.

## Notes for the next pass
1. Rewrite Section 5.2 once a separate sample-size sweep separates sampling noise from forecast mismatch.
2. Add figures: teaser, gain-versus-harm frontier, flip decomposition, human-check bars.
3. Replace "reliable replies" with the profile names in the abstract if space allows.
4. Check every sentence for length and banned words with the humanizer rules.

## Review log
Codex review of draft v1 (2026-12-04): 4/10 (notes/reviews/codex_review_2026-12-04_draft.md). Text fixes applied: sampling-versus-mismatch wording, 21 and 52 percent, scope of "second dataset", ratio 2 to 4, (0.5, 0.3) row, auditor framing, deployment advice removed. Still open: sample-size sweep with exact-channel endpoint and biased forecasts; reproducibility appendix (prior, continuation map, estimator, seeds, grids, TV set per intent, splits); absolute losses with always-stop; family-level paired intervals; human-check definitions and denominators; read Dong, Rao, Min, Mehri, Tang in context; compact equations and one mechanism figure.
