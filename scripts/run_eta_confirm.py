"""R024b: true eta sweep with confirmation questions added, kappa = 0.1 (dev-selected) vs kappa = 1 (full eta prior). Prints rows."""
import sys, time, itertools
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
import run_ablations as A
from rclarify.channels import Question
P = A.problem(3)
P.questions = list(P.questions) + [Question(tuple(int(th == a) for th in range(8)), 2.0, f"confirm{a}") for a in range(8)]
t0 = time.time()
for e in (0.0, 0.1, 0.2, 0.4):
    popu = A.pop([(0.95, .4), (0.5, .3), (0.2, .3)], [(e, 1.0)])
    for kappa in (0.1, 1.0):
        ags = A.agents(P, kappa=kappa)
        for name in (["RA-VoI", "nominal VoI", "update-off", "never ask"] if kappa == 0.1 else ["RA-VoI"]):
            t = A.evaluate(ags[name], popu); c = A.evaluate(ags[name], A.COOP)
            print(e, kappa, name, round(t.cost, 3), round(c.cost, 3), round(t.questions, 2), round(time.time() - t0))
    o = A.oracle(P, popu); print(e, "oracle", round(o.cost, 3))
