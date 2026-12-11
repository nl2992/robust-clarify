# Question-price frontier in the sandbox: RA-VoI vs fixed caps (N4)

Run: `python scripts/run_cost_frontier.py` (about 1 min) → `experiments/frontier/frontier.csv`. The settings are R021's (T = 3, nothing re-tuned). "cap-k" is nominal VoI with a budget of k questions, the sandbox analogue of ClarifyBench's cap-1 agent.

| c | policy | TEST cost | cooperative cost |
|---|---|---|---|
| 1 | RA-VoI | 9.91 | **3.41** |
| 1 | cap-1 | 9.85 | 7.07 (+107%) |
| 1 | cap-2 | **9.25** | 5.03 (+48%) |
| 2 | RA-VoI | 12.29 | **6.43** |
| 2 | cap-1 | 10.85 | 8.07 (+26%) |
| 2 | cap-2 | 11.25 | 7.03 (+9%) |
| 2 | never ask | **10.14** | 10.14 |
| 3 | RA-VoI | 11.57 | 8.57 |
| 3 | cap-1 | 11.85 | 9.07 |
| 3 | cap-2 | 12.62 | **8.54** |

Cooperative-cost percentages are relative to the per-user oracle, which is 3.41, 6.41 and 8.49 at c = 1, 2 and 3. At c = 0.5 every asking policy except the caps asks 3 questions, and cap-2 is cheapest on TEST (8.25) but costs 4.03 on cooperative users against 1.91. At c = 4 nobody asks.

## Reading
- **A fixed cap buys its savings on unreliable users by under-asking cooperative ones.** At c = 1 and 2, the caps beat RA-VoI on the mixed TEST population, but they cost 26 to 107% more than the oracle on cooperative users. RA-VoI stays within 0.3% of the oracle there.
- **At c = 3, RA-VoI beats cap-1 on both populations** (11.57 / 8.57 against 11.85 / 9.07), and it is within 0.4% of cap-2 on cooperative users while 8% cheaper on TEST.
- **No single cap is right across c.** cap-2 is best on TEST at c ≤ 1, never asking is best at c = 2, and RA-VoI is best among asking policies at c = 3. RA-VoI adapts to c without a tuned budget.
- **For ClarifyBench:** cap-1 wins there because coverage is flat, which corresponds to the sandbox's regime where questions buy little. The sandbox shows what happens once questions matter: a cap's cost moves onto cooperative users. This motivates the terse-user and OR-Clarify runs, where extra questions should change success.
- **Single-session RA-VoI is not the best TEST policy at c ≤ 2.** Its advantage there comes from carrying the user belief across sessions (`notes/sessions.md`), which a cap cannot do.
