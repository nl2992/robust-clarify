**Not yet: 7/10. The remaining blocker is CPU mechanism analysis, not LLM validation.** Round 12 substantially improves credibility: frozen transfer to fresh tasks, an independent channel mechanism, and informative failures.

What still blocks 8:

- **The decision principle overstates the mechanism.** Ask-to-stop flips establish conservative stopping; they do not establish protection specifically against few-sample uncertainty. On the frozen evaluation, decompose flips into avoided harmful asks versus suppressed beneficial asks, showing estimated and true ask advantage. Add exact-channel forecasts as a control to separate sampling error from systematic misspecification.
- **Bound the wording.** “Truthful harm ≤0.0002” is observed here, not a guarantee. “Cannot help confidently wrong forecasts” applies to the tested constructions.
- **Consolidate the protocol.** Publish one authoritative v5 specification; move superseded primaries into history and distinguish retrospective choices from the frozen round-12 check.

**No LLM calls are required for an 8/10 exploratory simulation contribution.** They are required to extend conclusions to actual model replies or validate `s_hat`. A clear mechanism account—not another favorable aggregate benchmark—is the smallest substantive step toward 8.

Assessment based on supplied evidence; same-family review is provisional.

SCORE: 7/10