"""Round 12 (CPU, synthetic channels, FRESH FAMILIES): ONE frozen evaluation on RegretBench OpenDomainQA (never used in rounds 1-11).
Frozen before running: constant penalty lambda=0.02 (PRIMARY); TV m=0.1 (n=10) / 0.25 (n=50) (secondary); k=min(2, #facets); 4 draws per family;
n_train in {10, 50}. Channel profiles: the round-5 profiles plus an INDEPENDENT mechanism hetero_random (per-intent truthful prob ~ U(0.4, 1.0),
the remainder on one random wrong value, seeded by task id). No tuning here. Reports achieved test harm next to gain."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import boot  # noqa: E402
from precheck_round5 import TEST, chan, estimate  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk, stop_risk  # noqa: E402

PROFILES = ["truthful", "erasure_25", "p70_20", "p50_30", "hetero_random"]
LAM = 0.02; M = {10: 0.1, 50: 0.25}
f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"

def hetero(q, seed):
    r = np.random.default_rng(seed); m = q.n_answers
    K = np.zeros((len(q.labels), m + 1))
    for t, lab in enumerate(q.labels):
        pt = r.uniform(0.4, 1.0); K[t, lab] = pt
        if m > 1:
            K[t, r.choice([a for a in range(m) if a != lab])] += 1.0 - pt
        else:
            K[t, m] = 1.0 - pt
    return K

if __name__ == "__main__":
    tasks, why = load(ROOT / "external/RegretBench/data/OpenDomainQA/test")
    print("loaded", len(tasks), "excluded", len(why), "reasons", {r: list(why.values()).count(r) for r in set(why.values())})
    tasks = [(t, l) for t, l in tasks if len(l) >= 1]
    fams = len({t.family_id for t, _ in tasks}); print("families", fams)
    out = {}
    for n in (10, 50):
        rng = np.random.default_rng(12000 + n); R = {p: [] for p in PROFILES}; F = {p: [] for p in PROFILES}
        for task, labels in tasks:
            k = min(2, len(labels)); loss = task.loss_matrix(); nh = len(task.hypotheses)
            for d_ in range(4):
                for p in PROFILES:
                    b = rng.dirichlet(np.full(nh, 2.0))
                    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
                    if p == "hetero_random":
                        sd = int(hashlib.md5(f"{task.task_id}|{d_}".encode()).hexdigest()[:8], 16)
                        Kt = [hetero(q, sd + i) for i, q in enumerate(qs)]
                    else:
                        Kt = [chan(p, TEST[p], q) for q in qs]
                    Kh = [estimate(K, n, rng) for K in Kt]
                    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
                    real = lambda d: realized_risk(d, b, loss, qs, Kt, mu)
                    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(k)]
                    base = real(controller("plugin", b, loss, qs, Kh, mu))
                    R[p].append({"pen": real(decide(b, loss, qs, [r + LAM for r in est])) - base,
                                 "tv": real(controller("robust", b, loss, qs, Kh, mu, eps=M[n] / np.sqrt(n))) - base,
                                 "oracle": real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt)) - base,
                                 "plug_abs": base, "stop_abs": stop_risk(b, loss)[0]})
                    F[p].append(task.family_id)
        print(f"\n== n_train={n} (families={len(set(F['truthful']))})")
        out[n] = {}
        for p in PROFILES:
            row = {a: boot([r[a] for r in R[p]], F[p], B=800) for a in ("oracle", "pen", "tv")}
            row["tv-pen"] = boot([r["tv"] - r["pen"] for r in R[p]], F[p], B=800)
            # absolute comparison with never asking (same frozen run): plug-in, penalty and oracle minus always-stop
            row["plug-stop"] = boot([r["plug_abs"] - r["stop_abs"] for r in R[p]], F[p], B=800)
            row["pen-stop"] = boot([r["plug_abs"] + r["pen"] - r["stop_abs"] for r in R[p]], F[p], B=800)
            row["oracle-stop"] = boot([r["plug_abs"] + r["oracle"] - r["stop_abs"] for r in R[p]], F[p], B=800)
            out[n][p] = {k_: list(v) for k_, v in row.items()}
            print(f"  {p:14s} " + "  ".join(f"{a} {f(v)}" for a, v in row.items()))
    (ROOT / "data/processed/precheck_round12.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
