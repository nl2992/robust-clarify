# RC-WP2a: matched baseline matrix (synthetic sandbox), 2026-12-01

Run: `python -I scripts/run_rescue_matrix.py` (15 s) → `experiments/rescue/matrix.csv`. Same problem, action menu, cost function and populations as `run_answerability.py`. Evaluation is exact, so there is no seed CI. Cap k is chosen on DEV only (k = 1: 8.43 vs 9.35 and 9.89). "SAGE-style EVPI" is a myopic nominal-VoI planner (adapted, not the published system); it coincides with nominal VoI here because the one-step and two-step choices agree.

## Single session, decision cost (lower is better)

| arm | TEST | closed-only | TEST, shared s | cooperative |
|---|---|---|---|---|
| answer now | 10.14 | 10.14 | 10.14 | 10.14 |
| **tuned cap (k=1, ask once)** | **9.19** | 11.23 | **8.55** | 5.09 |
| cap k=2 | 10.62 | 12.48 | 9.77 | 4.28 |
| nominal VoI = cap k=3 = myopic EVPI | 11.38 | 13.57 | 10.43 | 4.22 |
| static population channel (no updating) | 9.96 | 12.94 | 8.57 | 4.82 |
| RA-VoI shared s | 9.87 | 11.45 | 9.35 | 4.74 |
| RA-VoI grouped u | 10.35 | **10.73** | 10.29 | 4.40 |

## Findings (reported as found)

1. **The assessment's worry is confirmed in the sandbox.** The DEV-tuned one-question cap (9.19) beats every single-session RA-VoI arm on TEST (9.87 shared, 10.35 grouped) and on TEST with no group difference (8.55 vs 9.35). Within a session, adaptation does not beat a cap here.
2. **The cap pays on cooperative users.** It costs 5.09 against 4.22 for nominal VoI (+20.6%), well outside the 2% budget. Grouped RA-VoI costs 4.40 (+4.3%) and cap k=2 costs 4.28 (+1.6%). So the strongest baseline that meets the cooperative budget is cap k=2 (TEST 10.62), and against it grouped RA-VoI is 2.5% lower on TEST. That is far below the 10% gate.
3. **Closed-only users favour grouped RA-VoI** in a single session: 10.73 vs 11.23 for the cap (−4.4%) and 11.45 for shared s (−6.3%).
4. **Across sessions the picture improves, but the correct comparator is carry-over, not a static cap.** From `experiments/answerability/sessions.csv` at session 6: grouped u + η is 8.25 on TEST against 8.68 for shared s + η (−4.9%) and 9.19 for the static cap (−10.2%). On closed-only users it is 8.97 against 10.24 (−12.4%) and 11.23 for the cap (−20.1%). A cap that also carries η does not exist yet; building it is the open comparison.

## Verdict against the RC gate (≥10% vs the strongest feasible baseline)

- **Not met** in the single-session sandbox.
- **Met only against a static cap** across sessions, and only for the targeted closed-only population against the strongest adaptive baseline (−12.4%). On the mixed TEST population it is −4.9% against shared-propensity carry-over.
- HKUSTDial reading: the "Stronger" claim (learning how to ask) is supported for the targeted population, the "Higher" claim is not yet supported against strong controls. The claim must therefore be narrowed to returning users whose answerability differs by question format, with the cap as an explicit baseline.

## Next
- RC-WP2a-2: a cap with η carry-over (the fair returning-user baseline). Cheap, CPU only.
- RC-WP1: the matched-format benchmark, because the grouped advantage rests on answerability differing by format.
- Cached LLM transcripts for ClarifyBench/OR-Clarify (RC-WP2b) need the tuned-cap sweep k = 1..5; that uses only cached replies where trajectories coincide, and new calls otherwise (approval needed).

## Update: cap with carry-over (RC-WP2a-2)
Run: `python -I scripts/run_rescue_capcarry.py` → `experiments/rescue/capcarry.csv`. One-question cap using the shared-s + η carry-over, 6 sessions, same populations.

| population (session 6) | cap k=1 + carry | shared s + η carry | grouped u + η (ours) | ours vs strongest |
|---|---|---|---|---|
| TEST | 8.74 | 8.68 | 8.25 | −4.9% (vs shared carry) |
| closed-only users | 10.20 | 10.24 | 8.97 | −12.0% (vs cap + carry) |
| TEST, shared s | 8.59 | 8.43 | 8.46 | +0.4% (no group difference) |
| cooperative | 5.34 | 4.53 | 4.42 | −2.4% (vs shared carry) |

Reading: the carried cap is as strong as shared-propensity carry-over, so it is the right control. The ≥10% gate is met only on the closed-only population, the one built to differ by question format. On the mixed TEST population the gain is 4.9%, and with no group difference the method costs 0.4% more. The paper claim has to be "learning how to ask helps users whose answerability depends on question format", and RC-WP1 is what makes that claim testable with held-fixed information.
