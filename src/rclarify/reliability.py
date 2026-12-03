"""Label-free reliability signal and penalty map (pilot v3.2). No evaluator labels or true channel are used."""
from __future__ import annotations

from collections import Counter
from typing import Sequence

A_GRID = (0.0, 0.5, 1.0, 2.0)
TAU_GRID = (0.0, 0.05, 0.1, 0.2)
G_MAX = 0.5


def s_hat(samples: Sequence[Sequence[str]], valid: Sequence[str], w_dis: float = 0.5) -> float:
    """samples[r][j]: reply forecast j (of m) for row r. valid: the intent's predeclared reply set.
    s_hat = w_dis * mean(1 - modal agreement) + (1 - w_dis) * mean(share of samples outside `valid`)."""
    if not samples or any(len(r) == 0 for r in samples):
        raise ValueError("empty forecast samples")
    dis = con = 0.0
    for row in samples:
        dis += 1.0 - Counter(row).most_common(1)[0][1] / len(row)
        con += sum(x not in valid for x in row) / len(row)
    n = len(samples)
    return w_dis * dis / n + (1.0 - w_dis) * con / n


def penalty(s: float, a: float, tau: float) -> float:
    """g = clip(a * max(0, s - tau), 0, G_MAX); exactly 0 when s <= tau, so the decision equals plug-in."""
    if a < 0 or tau < 0:
        raise ValueError("a, tau must be >= 0")
    return min(G_MAX, a * max(0.0, s - tau))
