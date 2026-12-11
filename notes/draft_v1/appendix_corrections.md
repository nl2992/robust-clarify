# Appendix B. Correction variants

These analyses were moved out of the main text. They concern the total-variation ball and reliability-conditioned corrections, which are variants of the constant penalty in Section 5.

## B.1 Penalty or total-variation ball

The ball gains about 0.002 more than the penalty on the mistaken profiles in Table 3 of the main text, except (0.5, 0.3) at n of 50 (about 0.0000). It also costs two to four times as much on truthful and erasure profiles. At n of 50 it is worse than the plug-in rule on the random profile. We then gave both methods the same development-set harm budget. The difference between ball and penalty is at most 0.0009 in absolute size. It changes sign across harm budgets: at n of 10 the ball is better at a budget of 0.0005 and the penalty is better at 0.0025. Table B1 gives the selected settings, the realised loss increase on test families, and the paired differences.

| n | dev harm budget | λ / m selected | realised dev harm, penalty / ball | truthful, penalty / ball | erasure 25, penalty / ball | (0.7, 0.2) gain, penalty / ball | ball minus penalty, (0.7, 0.2) | ball minus penalty, (0.5, 0.3) |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.0005 | 0.02 / 0.075 | 0.0003 / 0.0004 | +0.0002 / +0.0001 | +0.0003 / +0.0002 | −0.0028 / −0.0037 | −0.0009 [−0.0017, −0.0003] | −0.0005 [−0.0014, +0.0000] |
| 10 | 0.001 | 0.03 / 0.1 | 0.0008 / 0.0006 | +0.0003 / +0.0002 | +0.0005 / +0.0004 | −0.0050 / −0.0050 | −0.0000 [−0.0002, +0.0002] | +0.0003 [+0.0000, +0.0010] |
| 10 | 0.0025 | 0.05 / 0.15 | 0.0023 / 0.0016 | +0.0015 / +0.0011 | +0.0020 / +0.0016 | −0.0069 / −0.0065 | +0.0005 [+0.0001, +0.0009] | +0.0005 [+0.0000, +0.0014] |
| 50 | 0.0005 | 0.02 / 0.15 | 0.0002 / 0.0003 | +0.0001 / +0.0001 | +0.0003 / +0.0002 | −0.0045 / −0.0045 | −0.0000 [−0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| 50 | 0.001 | 0.03 / 0.25 | 0.0008 / 0.0007 | +0.0005 / +0.0005 | +0.0008 / +0.0009 | −0.0057 / −0.0062 | −0.0005 [−0.0009, −0.0001] | +0.0000 [+0.0000, +0.0000] |
| 50 | 0.0025 | 0.05 / 0.35 | 0.0021 / 0.0015 | +0.0013 / +0.0011 | +0.0019 / +0.0015 | −0.0075 / −0.0076 | −0.0001 [−0.0003, +0.0000] | +0.0000 [+0.0000, +0.0000] |

Table B1. Comparison under common development harm budgets (`scripts/precheck_round11.py`). Each method's setting is chosen on development families as the one with the lowest summed loss on (0.7, 0.2) and (0.5, 0.3) among settings whose larger development loss increase on the truthful and erasure 25 profiles is within the budget. The realised development harm of the two selected settings differs, so this is not a comparison at identical harm. The remaining columns are realised on test families, with family-bootstrap intervals (B of 800). The gain columns are loss changes relative to the plug-in rule (negative is better); a negative ball-minus-penalty difference favours the ball. Test families were also inspected in earlier rounds, so these are not fresh-family results.

We therefore find no consistent winner across the tested budgets, although some individual differences are nonzero. We do not claim equivalence, and we do not claim comparison at identical realised harm. In the shifted-forecast runs of Section 5.3 the ball has radius zero for the exact channel, so it is not comparable there.

## B.2 Where the correction fails

Three boundaries limit the result.

First, in the confidently wrong forecasts we constructed, headroom remains that no tested correction recovers. When the forecast places all mass on one wrong reply, the oracle gain is 0.162 on truthful replies and 0.110 on erasure, and the penalty and ball change nothing. When the forecast overstates reliability, the oracle gain is 0.0415 on the mistaken profile and the corrections recover at most 0.0015.

Second, correcting by an estimate of reliability did not hold up. A correction scaled by a reliability estimate that uses true labels beat a frozen penalty on unseen channels. We then shifted every estimate by a bias shared within a task family, with standard deviation 0.1. Its harm on truthful replies reached +0.0058 (interval +0.0025 to +0.0091). A label-free proxy built from forecast spread was inert: tuning set the correction to zero.

Third, gains are channel-specific. Where oracle headroom is near zero, as on the (0.5, 0.3) profile at n of 50, no controller gains materially (the frozen penalty gain is 0.0000556 and the ball adds 0.0000128).
