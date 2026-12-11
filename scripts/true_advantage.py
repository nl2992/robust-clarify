"""True-advantage account of the sign (Codex r10 item 1). Same draws as sensitivity_mu_cost.py main (seed 7000+10*profile_index+n).
For each task-draw: A_q = R_stop - R_q under the true channel and the fixed map; Ahat_q from the estimated channel. Plug-in asks the question with max Ahat if > 0.
Reports, for paper map and matched map: share of draws with max_q A_q > 0, mean of max(A,0), mean estimation error e_q, mean A among asked, harm and ask rates."""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from sensitivity_mu_cost import *  # noqa

def run(p, n, refs=("0.8", "matched"), cost=0.05, dloss=0.25):
    tasks = load_tasks(); rng = np.random.default_rng(7000 + 10 * PROFILES.index(p) + (n or 0))
    out = {r: {"A": [], "e": [], "asked_A": [], "ask": [], "harm": []} for r in refs}
    for t, l in tasks:
        loss0 = t.loss_matrix(); nh = len(t.hypotheses)
        for d in range(4):
            b = rng.dirichlet(np.full(nh, 2.0))
            qs0 = [Question(lab, t.questions[i].cost, f"q{i}") for i, lab in enumerate(l[:2])]
            Kt = true_channels(p, t, qs0, d, t.task_id)
            Kh = [estimate(K, n, rng) for K in Kt] if n else Kt
            loss = np.array(loss0, dtype=float).copy(); loss[-1, :] = dloss
            qs = [Question(q.labels, cost, "q") for q in qs0]
            rs, _ = stop_risk(b, loss)
            for r in refs:
                Kref = Kt if r == "matched" else [ReplyChannel(float(r), 0.0).matrix(q) for q in qs]
                mu = [bayes_mu(b, Kref[i], loss) for i in range(2)]
                A = np.array([rs - ask_risk(b, Kt[i], mu[i], loss, cost) for i in range(2)])
                Ah = np.array([rs - ask_risk(b, Kh[i], mu[i], loss, cost) for i in range(2)])
                o = out[r]; o["A"].append(A.max()); o["e"].extend(list(Ah - A))
                j = int(Ah.argmax()); ask = Ah[j] > 0
                o["ask"].append(ask); o["harm"].append(bool(ask and A[j] < -1e-12))
                if ask: o["asked_A"].append(A[j])
    res = {}
    for r, o in out.items():
        A = np.array(o["A"]); e = np.array(o["e"])
        res[r] = {"P(maxA>0)": float((A > 1e-12).mean()), "mean max(A,0)": float(np.maximum(A, 0).mean()), "mean A|maxA>0": float(A[A > 1e-12].mean()) if (A > 1e-12).any() else 0.0,
                  "q90 maxA": float(np.quantile(A, 0.9)), "mean e": float(e.mean()), "sd e": float(e.std()), "ask": float(np.mean(o["ask"])), "harm": float(np.mean(o["harm"])),
                  "mean A|asked": float(np.mean(o["asked_A"])) if o["asked_A"] else 0.0, "N": len(A)}
    return res

if __name__ == "__main__":
    allr = {}
    for p, n in [("p70_20", 10), ("p70_20", 50), ("p50_30", 10), ("hetero_random", 10)]:
        allr[f"{p}|n={n}"] = run(p, n); print(p, n, json.dumps(allr[f"{p}|n={n}"], indent=1), flush=True)
    (ROOT / "data/processed/true_advantage.json").write_text(json.dumps(allr, indent=1))
