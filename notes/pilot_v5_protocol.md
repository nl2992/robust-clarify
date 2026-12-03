# Pilot v5: authoritative specification (exploratory, simulation-first). Supersedes notes/pilot_v3_protocol.md (kept in notes/pilot_history_v3_to_v5.md).
No LLM calls have been made. Status of every choice below is marked R (retrospective, chosen after inspecting shared-family results) or F (frozen before a fresh evaluation).

## Claim
In a one-question ask-or-stop controller with a fixed continuation map, a constant penalty on the plug-in ask risk reduces expected loss when replies are less reliable than the channel estimate suggests, at small cost on truthful replies, in the tested synthetic channel constructions. Exploratory finite-adapter study.

## Controllers and parameters
- Primary (F, round 12): constant penalty lambda = 0.02 added to every estimated ask risk; ties go to stop. Chosen on ProductRecommendation dev families (R).
- Secondary (F): TV-ball robust ask risk, radius m/sqrt(n), m = 0.1 at n=10, 0.25 at n=50. TV vs penalty is compared at equal truthful/erasure harm; no consistent advantage (round 11, R); equivalence not established.
- Exploratory, not part of the claim: reliability-conditioned penalty (round 5 label-identified signal; round 7 label-free proxy was inert; LLM-observable s_hat in src/rclarify/reliability.py is untested).

## Evidence in hand (all synthetic channels, shared RegretBench families unless stated)
1. Plug-in over-asks under mistaken replies; headroom up to 0.02 at n=10 (rounds 1-3).
2. Frozen penalty/TV reduce loss 0.003 to 0.011 on mistaken profiles with truthful/erasure harm <= 0.0006 (rounds 8, 10, 11).
3. Fresh-family replication, frozen parameters, independent mechanism hetero_random (F, round 12, OpenDomainQA, 3,407 records).
4. Mechanism (round 13): gains come from ask-to-stop flips of marginal asks whose estimated advantage (+0.01) is negative in truth; with an exact channel forecast the plug-in over-asks never, so over-asking here is sampling-error driven.
5. Boundaries: confidently wrong forecasts leave 0.04 to 0.16 headroom that no frozen correction recovers (round 9, tested constructions only); systematic family-level bias of sigma >= 0.1 breaks conditioned correction (round 6); gains are channel specific and vanish when headroom is zero.

## Margins and statistics
- Benefit margin 0.003 and harm margin 0.005 in expected-loss units (R, decision relevance, not detectability). Family-bootstrap CIs, B=800. Observed harms are observations, not guarantees.
- Power analyses (rounds 5, 6, 8) are conditional sensitivity analyses, not detectability limits.
- Multiplicity: no confirmatory family; all configurations are reported (round 10 map, round 11 frontier).

## What would change the claim
LLM replies (not simulated channels), a validated label-free reliability signal, fresh domain beyond RegretBench, and non-fixed continuation maps. Local models parse-checked: Qwen2.5-1.5B (8/8 JSON) and Qwen2.5-3B (6/8); no pilot call has been run, and any run follows llm-run-budget-rules with the 2,160-call ledger.
