# Sample-size and mismatch sweep (CPU, synthetic), 2026-12-04

Script `scripts/sweep_sample_size.py`; raw cells in `data/processed/sweep_sample_size.json` (gitignored; rerun to regenerate). ProductRecommendation tasks with at least two questions (176 tasks, 6 draws each), channel estimated from n sampled replies per intent, or exact, or exact/sampled with a systematic shift of the forecast. Frozen penalty 0.02; TV radius m/sqrt(n) with m=0.1 and 0.25 (radius 0 for exact forecasts, so TV equals plug-in there). Intervals resample task families (B=600). "Harmful ask" = plug-in asks and the true ask risk exceeds the stop risk. "Missed ask" = plug-in stops and the oracle asks. All loss numbers are expected loss under the true channel; the oracle is optimal for the fixed continuation map.

## Sampling error alone (profile p70_20: 0.7 truthful, 0.2 misleading)
| n | plug-in asks | harmful asks | penalty asks | plug-in loss | penalty loss | oracle | always-stop | penalty minus plug-in | share of plug-in-to-oracle gap closed |
|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.593 | 0.571 | 0.527 | 0.2389 | 0.2337 | 0.2128 | 0.2135 | -0.0052 | 20% |
| 10 | 0.503 | 0.484 | 0.421 | 0.2305 | 0.2277 | 0.2149 | 0.2157 | -0.0028 | 18% |
| 20 | 0.445 | 0.421 | 0.310 | 0.2294 | 0.2255 | 0.2169 | 0.2176 | -0.0039 [-0.0047,-0.0033] | 31% |
| 50 | 0.333 | 0.312 | 0.164 | 0.2221 | 0.2178 | 0.2139 | 0.2145 | -0.0043 [-0.0049,-0.0037] | 52% |
| 100 | 0.257 | 0.234 | 0.096 | 0.2228 | 0.2189 | 0.2168 | 0.2176 | -0.0039 | 64% |
| 200 | 0.138 | 0.113 | 0.031 | 0.2200 | 0.2175 | 0.2171 | 0.2179 | -0.0024 | 83% |
| exact | 0.022 | 0.000 | 0.016 | 0.2155 | 0.2156 | 0.2155 | 0.2162 | +0.0001 | not applicable |
Truthful profile: plug-in and oracle are equal at every n (loss about 0.055; asks 0.93); the penalty costs +0.0001 to +0.0002; TV m=0.25 costs +0.0072 at n=5, +0.0030 at n=10, +0.0005 at n=50. Profile (0.5, 0.3): plug-in asks drop from 0.247 (n=5) to 0.000 (n=100); penalty gain -0.0091 (n=5), -0.0051 (n=10), -0.0026 (n=20), about 0 from n=50.
Harmful asks fall steadily with n and are zero with the exact channel, so in these constructions the over-asking comes from finite-sample estimation. It is still 0.113 at n=200.

## Systematic mismatch (forecast overstates reliability by beta)
| forecast | profile | plug-in asks (harmful) | plug-in loss | penalty loss | oracle | always-stop | penalty minus plug-in | gap closed |
|---|---|---|---|---|---|---|---|---|
| exact, overstated 0.1 | p70_20 | 0.797 (0.775) | 0.2394 | 0.2363 | 0.2156 | 0.2161 | -0.0030 [-0.0042,-0.0021] | 13% |
| exact, overstated 0.2 | p70_20 | 0.931 (0.909) | 0.2570 | 0.2538 | 0.2160 | 0.2167 | -0.0032 | 8% |
| exact, overstated 0.2 | p50_30 | 0.782 (0.782) | 0.3347 | 0.3267 | 0.2178 | 0.2178 | -0.0080 [-0.0106,-0.0057] | 7% |
| n=50, overstated 0.1 | p50_30 | 0.125 (0.125) | 0.2341 | 0.2229 | 0.2166 | 0.2166 | -0.0112 | 64% |
| n=50, overstated 0.2 | p50_30 | 0.808 (0.808) | 0.3406 | 0.3300 | 0.2164 | 0.2164 | -0.0105 | 8% |
| exact, understated 0.1 | truthful | 0.828 (missed 0.108) | 0.0609 | 0.0647 | 0.0552 | 0.2149 | +0.0039 [+0.0027,+0.0052] | harms |
TV is not defined for the exact-forecast rows here (radius 0, equals plug-in). At n=50 with a 0.1 overstatement, TV m=0.25 gains -0.0069 (p70_20) and -0.0149 (p50_30), more than the penalty, at +0.0004 truthful cost.

## What this changes in the draft
1. Sampling error and forecast mismatch are separate sources. Sampling error alone produces harmful asks that shrink with n and are removed by an exact channel; a penalty of 0.02 closes 18% to 86% of the plug-in-to-oracle gap depending on n (share grows with n because the gap shrinks).
2. A systematic overstatement of reliability by 0.1 to 0.2 produces far larger losses (plug-in loss up to 0.34, against 0.22 for always-stop) than sampling error does. The constant penalty closes only 7% to 13% of that gap when the forecast is exact apart from the shift. The correction is therefore mainly a remedy for sampling error, and the title and abstract must not imply it handles misspecification.
3. In the mistaken profiles always-stop beats the plug-in and the penalty at every n up to 200 (for example n=50: stop 0.2145, penalty 0.2178, plug-in 0.2221). The penalty reduces a loss that a trivial policy avoids entirely in these profiles. The draft must report always-stop next to every loss gain, and the practical value claim must be limited accordingly.
4. A penalty also harms when the forecast understates reliability (+0.0039 on truthful replies at 0.1 understatement), which supports restricting claims to the tested direction of error.
5. "The unnecessary asks dominate" in the Introduction holds for overstated reliability and sampling noise in these profiles, and fails for understated reliability (missed asks 0.108).
