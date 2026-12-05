# Round 10 (CPU, synthetic, EXPLORATORY): sensitivity map and decision mechanism

Script `scripts/precheck_round10.py`. All configurations reported, none selected. Mean (controller - plug-in) in loss units, shared test families, k=2, 4 draws per family. TV radius m/sqrt(n); penalty lambda.

n_train=10 (selected rows; full map in `data/processed/precheck_round10.json`, gitignored; rerun the script):
| controller | truthful | erasure_25 | p90_05 | p70_20 | p50_30 | p40_40 |
|---|---|---|---|---|---|---|
| tv m=0.1 | +0.0003 | +0.0005 | +0.0007 | -0.0058 | -0.0113 | -0.0015 |
| tv m=0.25 | +0.0030 | +0.0053 | +0.0047 | -0.0145 | -0.0157 | -0.0023 |
| tv m=0.5 | +0.0173 | +0.0719 | +0.0439 | -0.0191 | -0.0180 | -0.0023 |
| pen 0.02 | +0.0001 | +0.0002 | +0.0002 | -0.0031 | -0.0079 | -0.0015 |
| pen 0.05 | +0.0012 | +0.0024 | +0.0015 | -0.0090 | -0.0139 | -0.0023 |
| oracle | 0.0000 | -0.0001 | -0.0008 | -0.0200 | -0.0180 | -0.0023 |

n_train=50: tv m=0.25: truthful +0.0006, erasure +0.0010, p70_20 -0.0043; pen 0.02: +0.0003, +0.0002, -0.0033; oracle p70_20 -0.0074; p50_30 and p40_40 have about zero headroom.

Mechanism (p70_20, per 1,000 draws; counts of draws out of 328 at n=10, 328 at n=50):
- Every loss change comes from ask-to-stop flips. There are no stop-to-ask flips and no question switches for either controller.
- n=10: TV (m=0.1) flips 42 draws, -5.79 loss per 1,000; penalty 0.02 flips 25, -3.10. n=50: TV (m=0.25) flips 66, -4.29; penalty 51, -3.31.
- TV flips more cases than a constant penalty because its penalty scales with how much worst-case reply mass moves the continuation, so it targets asks whose value depends on trusting the reply. It also over-flips: when the radius exceeds the matched value, flips of truly valuable asks appear (truthful +0.0030 at m=0.25, n=10; +0.1594 at m=1.0), reversing the advantage.
- Matched-radius point: gain per unit harm is best near m=0.1 at n=10 and m=0.25 at n=50 (the dev picks). A constant penalty with the same truthful harm (pen 0.05 at n=10: +0.0012 truthful, -0.0090 p70_20) is comparable to TV m=0.1 plus a margin; the TV advantage in round 8 is partly a matter of where on the harm frontier each is tuned. Compare at equal truthful harm before claiming TV superiority.
