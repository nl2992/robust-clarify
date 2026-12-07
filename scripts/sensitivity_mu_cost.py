"""Sensitivity of the over-asking sign to the continuation map, question cost and deferral loss (notes/sensitivity_plan.md).
ProductRecommendation, 176 tasks with >= 2 questions (test + dev families pooled, as in the sweep), first two questions, 4 draws per task.
Axes: reference channel for mu in {rho_ref 0.6..1.0 (mislead 0), matched to the true profile}; question cost {0.02,0.05,0.10} at d=0.25;
deferral loss {0.15,0.40} at cost 0.05 for the paper map and the matched map. Profiles: truthful, p70_20, p50_30, hetero_random. n in {10, 50, exact}.
Controllers: plug-in, penalty 0.02 (frozen), oracle; reported minus always-stop with family bootstrap (B=800, seed 0 in `boot`).
Modes: `repro` reproduces Table 1b (plug-in minus always-stop at p70_20, n=10, sweep seed) before the main run; `main` runs the grid.
Hard cap: aborts after MAX_SECONDS of wall time."""
import hashlib, json, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
from precheck_round2 import boot  # noqa: E402
from precheck_round5 import TEST, chan, estimate  # noqa: E402
from precheck_round12 import hetero  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk, stop_risk  # noqa: E402

MAX_SECONDS = 90 * 60
PROFILES = ["truthful", "p70_20", "p50_30", "hetero_random"]
SETTINGS = [("n=10", 10), ("n=50", 50), ("exact", None)]
REFS = ["0.6", "0.7", "0.8", "0.9", "1.0", "matched"]
CONDS = [(r, c, 0.25) for r in REFS for c in (0.02, 0.05, 0.10)] + [(r, 0.05, d) for r in ("0.8", "matched") for d in (0.15, 0.40)]
f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"


def conds_for(task, qs_cost_free, b, Kt, Kh, loss0, ref, cost, dloss):
    loss = np.array(loss0, dtype=float).copy(); loss[-1, :] = dloss
    qs = [Question(q.labels, cost, q.text) if hasattr(q, "text") else Question(q.labels, cost, "q") for q in qs_cost_free]
    if ref == "matched":
        Kref = Kt
    else:
        Kref = [ReplyChannel(float(ref), 0.0).matrix(q) for q in qs]
    mu = [bayes_mu(b, Kref[i], loss) for i in range(len(qs))]
    rs, _ = stop_risk(b, loss)
    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(len(qs))]
    pl = controller("plugin", b, loss, qs, Kh, mu); orc = controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt)
    pen = decide(b, loss, qs, [r + 0.02 for r in est])
    tr = ask_risk(b, Kt[pl.question], mu[pl.question], loss, qs[pl.question].cost) if pl.action == "ask" else None
    return {"plug": real(pl) - rs, "pen": real(pen) - rs, "orc": real(orc) - rs, "ask": pl.action == "ask",
            "harm": pl.action == "ask" and tr > rs + 1e-12, "orc_ask": orc.action == "ask"}


def true_channels(p, task, qs, d, rng_seed_key):
    if p == "hetero_random":
        sd = int(hashlib.md5(f"{rng_seed_key}|{d}".encode()).hexdigest()[:8], 16)
        return [hetero(q, sd + i) for i, q in enumerate(qs)]
    return [chan(p, TEST[p], q) for q in qs]


def load_tasks():
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    return [(t, l) for t, l in tasks if len(l) >= 2]


def repro():
    tasks = load_tasks(); n = 10
    rng = np.random.default_rng(4040 + n)
    out = {}
    for p in ["truthful", "p70_20", "p50_30"]:   # sweep order shares one rng across profiles
        diffs = []
        for t, l in tasks:
            for _ in range(6):
                loss = t.loss_matrix(); nh = len(t.hypotheses); b = rng.dirichlet(np.full(nh, 2.0))
                qs = [Question(lab, t.questions[i].cost, f"q{i}") for i, lab in enumerate(l[:2])]
                Kt = [chan(p, TEST[p], q) for q in qs]; Kh = [estimate(K, n, rng) for K in Kt]
                diffs.append(conds_for(t, qs, b, Kt, Kh, loss, "0.8", 0.05, 0.25)["plug"])
        out[p] = float(np.mean(diffs))
    ref = json.loads((ROOT / "data/processed/sweep_sample_size.json").read_text())["n=10|p70_20"]
    print("repro p70_20 plug-stop:", out["p70_20"], "sweep:", ref["L_plug"] - ref["L_stop"])
    assert abs(out["p70_20"] - (ref["L_plug"] - ref["L_stop"])) < 1e-9, "reproduction failed"
    print("REPRODUCED")


def main():
    t0 = time.time(); tasks = load_tasks(); res = {}
    qpath = ROOT / "data/processed/sensitivity_mu_cost.json"
    for p in PROFILES:
        for sname, n in SETTINGS:
            rng = np.random.default_rng(7000 + 10 * PROFILES.index(p) + (n or 0))
            R = {c: [] for c in CONDS}; F = []
            for t, l in tasks:
                loss = t.loss_matrix(); nh = len(t.hypotheses)
                for d in range(4):
                    b = rng.dirichlet(np.full(nh, 2.0))
                    qs = [Question(lab, t.questions[i].cost, f"q{i}") for i, lab in enumerate(l[:2])]
                    Kt = true_channels(p, t, qs, d, t.task_id)
                    Kh = [estimate(K, n, rng) for K in Kt] if n else Kt
                    F.append(t.family_id)
                    for c in CONDS:
                        R[c].append(conds_for(t, qs, b, Kt, Kh, loss, *c))
            for c in CONDS:
                rows = R[c]
                row = {"plug-stop": list(boot([r["plug"] for r in rows], F, B=800)), "pen-stop": list(boot([r["pen"] for r in rows], F, B=800)),
                       "oracle-stop": list(boot([r["orc"] for r in rows], F, B=800)), "ask": float(np.mean([r["ask"] for r in rows])),
                       "harm": float(np.mean([r["harm"] for r in rows])), "oracle_ask": float(np.mean([r["orc_ask"] for r in rows]))}
                res[f"{p}|{sname}|{c[0]}|{c[1]}|{c[2]}"] = row
            print(f"{p} {sname} done {time.time()-t0:.0f}s", flush=True)
            qpath.write_text(json.dumps(res, indent=1), encoding="utf-8")
            if time.time() - t0 > MAX_SECONDS:
                print("ABORT: wall-time cap"); return
    print("finished", time.time() - t0)


if __name__ == "__main__":
    {"repro": repro, "main": main}[sys.argv[1]]()
