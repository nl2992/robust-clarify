# ARIS review bundle: Robust-Clarify one-question track (2026-12-03)

Reviewer settings: Codex gpt-6.1-sol, effort MEDIUM (user instruction 2026-12-03; never above high).
No model/LLM experiments have been run for this track. Everything below is CPU-only code and data audit.

## Protocol under review
`configs/pilot_v1.yaml` (proposed, not frozen): 36 ClarifyBench task families, 3 model families,
<=3 shared questions, <=4 semantic replies, one actual clarification, 2,160 planned calls (cap 2,500).
Primary contrasts: full channel-uncertainty (TV-ball) controller vs calibrated plug-in VoI and vs scalar
reliability VoI, with a fixed shared continuation map mu_q. Contribution candidate: question-dependent
reply-channel uncertainty beyond calibrated point estimates and scalar corrections.

## Built so far (all tested, 107 pytest passing)
- `one_step.py`: plugin / scalar / TV-robust / oracle controllers, fixed mu, tie to stop; E0 checks pass
  (zero radius = plugin, monotone in radius, true-channel optimality, harmful-misleading flip).
- `schemas.py`: public/private split, leakage guard, common-random-number reply draws.
- `splits.py`, `first_request.py`, `audit.py`, `scoring.py`, `ledger.py`, dry-run script.

> CORRECTIONS (same day, after review): (a) the grounding figures originally quoted here ("164/177, 13 rejected")
> were wrong. Correct figures for the first heuristic version, over the 261 files with #calls == #requests:
> 225 checkable (169 grounded >= 0.5, 6 better grounded in a later request, 50 weak) and 36 with nothing checkable;
> 238 accepted, 23 rejected. (b) The rule is now tightened: accept only with grounding >= 0.5, so 36 + 50 weak
> accepts are gone and eligible pilot files fall from 242 to 181. (c) ClarifyBench-I is defined in the SAGE paper:
> queries that fail at face value (invalid parameters, conflicting constraints, impossible conditions); ground
> truth is the corrected call, so defer=0 was WRONG and is reverted (notes/infeasible_definition.md).

## Data findings (ClarifyBench commit a85d4f9)
- 602 readable files (+2 empty) -> 252 linked families; 186 families mix E/A/I variants.
- Ground truth is ONE flat call list across all requests; no per-request split; upstream `success` spans all requests.
- Only 35/601 supported tasks have no follow-ups. First-request cut is a heuristic: if #calls == #requests,
  call 0 = request 1 (261 files; see correction above). 329 files unresolved.
- Upstream bug: VehicleControlAPI plugin registers as `vehicle_control` but main.py looks up `vehicle`, so
  `initialize_from_config` is skipped (123 files). Vehicle tasks excluded from pilot.
- Pilot redrawn: 36 families, 12 per stratum, only from supported + first-request-resolved + valid-state files.

## OPEN PROBLEM 1: what is the `I` split?
The review that proposed this protocol called ClarifyBench_I "infeasible". The repo and upstream README never
define it. I loaded the 12 pilot `I` tasks by hand. Most first queries are fully specified and executable
(highlight_text with pages and terms, redact_text, rename, extract_pages). Several have an invalid value whose
ground truth is a RECOVERY path: query asks for page 22 while GT uses page 18; unknown airport code with GT
list_all_airports; "cancel my order 93946" with GT call0 update_market_status (mapping looks wrong).
I set (on the user's decision, which rested on my "infeasible = defer is correct" framing) infeasible-defer loss 0
and execute loss 1. That seems unjustified if I-tasks expect a recovery action. Also tasks like 3b40af0e suggest
the one_to_one first-request cut can map call 0 to the wrong request.

## OPEN PROBLEM 2: controlled-track construction
No task yet has <=8 public hypotheses, <=8 executable actions, <=3 shared questions, <=4 reply values.
Hypotheses must come from public info only (no private user_intention). Not built.

## Other unresolved
model revisions (only Phi-4-mini, Qwen2.5-3B, Qwen3-1.7B on disk; need 3 distinct families), whether reply parsing
is a model call (missing from the ledger), question-dependent channel, independent generator, radius grid,
power simulation, hand audit of the first-request cut.

## Questions for the reviewer
1. Is the one-question controlled track on ClarifyBench worth building, given the first-request cut is heuristic
   and ground truth is a single flat list? Or should the primary controlled benchmark be RegretBench
   ProductRecommendation (public options, hidden preferences, cleaner outcome) with ClarifyBench as external?
2. How should the `I` stratum be treated (rename "infeasible"? drop terminal-loss asymmetry? report separately)?
3. What is the cheapest valid way to construct <=8 public hypotheses and actions per ClarifyBench task without
   private-label leakage, and is it credible for a 36-task pilot?
4. What is the biggest threat that would make the pilot uninformative, and what CPU-only check should precede
   any model call?
5. Rank the next three actions.

## UPDATE 2: after the Opus advisor pass (read these too)
- Files: notes/infeasible_definition.md (defer=0 reverted), notes/precheck_disagreement.md (CPU pre-check on RegretBench
  ProductRecommendation controlled adapter, src/rclarify/adapters/regretbench.py, scripts/precheck_disagreement.py).
- Pre-check headline: controllers disagree, but headroom (true-channel oracle vs raw empirical plug-in) is <= 0.0205 absolute
  (n_train=10) and 0.0061 (n_train=50), only under mistaken replies; under pure erasure no controller beats plug-in;
  radii >= 1/sqrt(n) stop asking and cost +0.165 on truthful replies. A shrunk plug-in and the scalar correction track
  the raw plug-in. The proposed absolute gate of 0.02 is at/above the oracle ceiling.
- Proposed next: (1) headroom-relative gate; (2) stronger plug-in pooled by question type; (3) RegretBench grouped split + pilot.

## Questions for Codex (answer concisely, adversarially, verify against the files)
A. Is the pre-check design sound? Look for flaws that could make robust look worse or better than it truly is
   (Khat construction, shared mu, prior, radius scaling, evaluating on the same prior, winner's-curse explanation).
B. Is the headroom-relative gate the right fix, or should the claim itself change (e.g. to a diagnostic paper on
   selection bias in plug-in VoI under mistaken replies)? What should the primary contrast become?
C. What strongest plug-in baseline should be added, and what cheap CPU experiment would best discriminate
   "robust helps" from "any shrinkage/optimism correction helps"?
D. Is making RegretBench the primary controlled benchmark right, given the controlled modification discloses the
   intent set and item grouping? What leakage or validity threat is most serious?
E. Rank the next three actions and say what result would make you stop pursuing the method claim.
