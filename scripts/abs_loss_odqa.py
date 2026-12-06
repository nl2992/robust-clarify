"""Absolute expected losses (plug-in, penalty 0.02, oracle, always-stop) on OpenDomainQA, same setup as round 12 (2 draws per record, fresh seed). CPU only."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
from precheck_round5 import TEST, chan, estimate  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, realized_risk, stop_risk  # noqa: E402
tasks, _ = load(ROOT / "external/RegretBench/data/OpenDomainQA/test")
for n in (10, 50):
    for p in ("truthful", "p70_20", "p50_30"):
        rng = np.random.default_rng(777 + n); A = {k: [] for k in ("plug", "pen", "orc", "stop")}
        for t, labels in tasks:
            k = min(2, len(labels)); loss = t.loss_matrix(); nh = len(t.hypotheses)
            for _ in range(2):
                b = rng.dirichlet(np.full(nh, 2.0)); qs = [Question(l, t.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
                Kt = [chan(p, TEST[p], q) for q in qs]; Kh = [estimate(K, n, rng) for K in Kt]
                mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
                real = lambda d: realized_risk(d, b, loss, qs, Kt, mu); est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(k)]
                A["plug"].append(real(controller("plugin", b, loss, qs, Kh, mu))); A["pen"].append(real(decide(b, loss, qs, [r + 0.02 for r in est])))
                A["orc"].append(real(controller("oracle", b, loss, qs, Kh, mu, true_channels=Kt))); A["stop"].append(stop_risk(b, loss)[0])
        print(f"n={n:2d} {p:8s} plug {np.mean(A['plug']):.4f} pen {np.mean(A['pen']):.4f} oracle {np.mean(A['orc']):.4f} always-stop {np.mean(A['stop']):.4f}  ({len(A['plug'])} draws)")
