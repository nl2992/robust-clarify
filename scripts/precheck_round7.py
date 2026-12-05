"""Round 7 (CPU, synthetic): the round-5 pipeline with a LABEL-FREE signal s_lf instead of label-identified mis_hat,
plus an independent confidently-wrong mechanism. Same tuning on the DEV mixture, same test families, same power code.
s_lf = mean over rows/questions of (1 - max reply probability of the forecast row), i.e. expected sampled disagreement
(the NULL column counts as a reply). No true labels are used."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
src = (ROOT / "scripts/precheck_round5.py").read_text(encoding="utf-8")
src = src.replace("__file__", repr(str(ROOT / "scripts/precheck_round5.py")))
src = re.sub(r"def mis_hat\(Kh, qs\):.*?\n\n\n",
             "def mis_hat(Kh, qs):\n    return float(np.mean([np.mean(1.0 - K.max(axis=1)) for K in Kh]))\n\n\n", src, flags=re.S)
src = src.replace('    if name != "concentrated":',
                  '    if name == "confident_wrong":\n        K = ReplyChannel(0.2, 0.0).matrix(q); m = q.n_answers\n'
                  '        for t, lab in enumerate(q.labels):\n            K[t, :m] = 0.0; K[t, (lab + 1) % m if m > 1 else lab] = 1.0; K[t, m] = 0.0\n        return K\n'
                  '    if name != "concentrated":')
src = re.sub(r"TEST = \{", 'TEST = {"confident_wrong": (0.0, 0.0), ', src, count=1)
src = src.replace("precheck_round5.json", "precheck_round7.json")
exec(compile(src, "precheck_round5_lf", "exec"), {"__name__": "__main__"})
