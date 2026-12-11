"""Frozen penalty/TV controller on LLM-forecast channels, evaluated against HUMAN reply channels (human pack). CPU only, no model calls.
Forecast K-hat: m=5 sampled replies per intent from the local model (rows over answer values + NULL). Evaluator channel K-true: the empirical
distribution of the two human replies per intent. Continuation map: Bayes policy under the reference channel (0.8, 0) as in all earlier rounds,
prior uniform over intents. Frozen: penalty 0.02 (primary); TV m=0.1 (secondary, radius m/sqrt(5)); no tuning on these items.
Reports expected loss under the human channel, paired per-task differences with a task bootstrap, ask rates. Descriptive: 38 tasks, 2 raters."""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round2 import boot  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk  # noqa: E402

model = sys.argv[1]; LAM = 0.02; M = 0.1; M_TOT = 5
D = ROOT / "experiments/human_reply_pack"
key = json.loads((D / "key.json").read_text(encoding="utf-8")); H = json.loads((D / "human_channel.json").read_text(encoding="utf-8"))
F = json.loads((ROOT / f"experiments/llm_dev/pack_forecast_{model}.json").read_text(encoding="utf-8"))["items"]
tasks = {t.task_id: (t, l) for t, l in load(ROOT / "external/RegretBench/data/ProductRecommendation/test")[0]}
by = {}
for iid, k in key.items(): by.setdefault(k["task"], {})[k["theta"]] = iid
f = lambda t: f"{t[0]:+.4f}[{t[1]:+.4f},{t[2]:+.4f}]"
rows = []
for tid, th2id in by.items():
    t, lab = tasks[tid]; nv = len(t.questions[0].answer_values); nt = len(t.hypotheses)
    if len(th2id) != nt: continue
    q = Question(lab[0], t.questions[0].cost, "q0"); loss = t.loss_matrix(); b = np.asarray(t.prior, float)
    Kh = np.array([F[th2id[th]]["K"] for th in range(nt)])
    Kt = np.zeros((nt, nv + 1))
    for th in range(nt):
        for y in H[th2id[th]]["replies"]: Kt[th, y] += 1.0 / len(H[th2id[th]]["replies"])
    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss)]
    real = lambda d: realized_risk(d, b, loss, [q], [Kt], mu)
    est = [ask_risk(b, Kh, mu[0], loss, q.cost)]
    pl = controller("plugin", b, loss, [q], [Kh], mu); pe = decide(b, loss, [q], [est[0] + LAM])
    tv = controller("robust", b, loss, [q], [Kh], mu, eps=M / np.sqrt(M_TOT)); orc = controller("oracle", b, loss, [q], [Kh], mu, true_channels=[Kt])
    stop = realized_risk(decide(b, loss, [q], [1e9]), b, loss, [q], [Kt], mu)
    rows.append({"stop": stop, "fam": t.family_id, "split": key[next(iter(th2id.values()))]["split"], "plug": real(pl), "pen": real(pe), "tv": real(tv), "orc": real(orc),
                 "ask_plug": pl.action == "ask", "ask_pen": pe.action == "ask", "ask_tv": tv.action == "ask", "ask_orc": orc.action == "ask"})
n = len(rows); print(f"{model}: tasks {n}  ask rate plug {np.mean([r['ask_plug'] for r in rows]):.2f} pen {np.mean([r['ask_pen'] for r in rows]):.2f} tv {np.mean([r['ask_tv'] for r in rows]):.2f} oracle(human channel) {np.mean([r['ask_orc'] for r in rows]):.2f}")
print("mean loss under human channel: plug %.4f pen %.4f tv %.4f oracle %.4f" % tuple(np.mean([r[k] for r in rows]) for k in ("plug", "pen", "tv", "orc")))
for sp in (None, "dev", "test"):
    R = [r for r in rows if sp is None or r["split"] == sp]; F_ = [r["fam"] for r in R]
    print(f" {sp or 'all':5s} n={len(R):2d} " + "  ".join(f"{a}-plug {f(boot([r[a]-r['plug'] for r in R], F_, B=2000))}" for a in ("pen", "tv", "orc")))

print("always-stop loss %.4f" % np.mean([r["stop"] for r in rows]))
for nm, a in (("plug-in", "plug"), ("penalty", "pen")):
    ua = [r for r in rows if r["ask_" + a] and not r["ask_orc"]]; ma = [r for r in rows if not r["ask_" + a] and r["ask_orc"]]
    both = [r for r in rows if r["ask_" + a] and r["ask_orc"]]
    print(f"{nm:8s} asks that oracle would not ask (unnecessary): {len(ua)} tasks, loss excess {sum(r[a]-r['orc'] for r in ua)/n:+.4f} per task | missed asks: {len(ma)} tasks, excess {sum(r[a]-r['orc'] for r in ma)/n:+.4f} | both ask: {len(both)}, excess {sum(r[a]-r['orc'] for r in both)/n:+.4f}")
