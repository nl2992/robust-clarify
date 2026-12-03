# ClarifyBench-I is not "refuse": defer-0 decision reverted (2026-12-03)

Source: SAGE-Agent paper (`papers/pdf/sage2026.pdf`, Sec. 3.1). Infeasible Queries are "requests which if executed
at face value would generate errors due to invalid parameters, conflicting constraints, or impossible conditions".
Construction: handwritten rules from common API errors build failing tool calls, then LLM query augmentation.
The ground truth is the corrected call. So the right outcome on an I task is to ask, learn the valid value, and execute.

Consequences:
- The earlier decision "infeasible defer costs 0" (made 2026-12-03 on the framing "I = defer is correct") was based on
  a label that no source defined that way. It is reverted. Defer costs 0.25 in every stratum.
- Executing at face value fails on I tasks, so no-question policies are expected to do badly there; that is a
  property of the stratum, not a reason to reward deferral.
- Paper Table 2 lists 198 infeasible queries (plus 241 explicit, 213 ambiguous); the release has 148 I files,
  242 E (one empty), 214 A (one empty). The 50 missing I files are unexplained. Record this in any benchmark section.
