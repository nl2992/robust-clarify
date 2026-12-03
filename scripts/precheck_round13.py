"""Round 13 (CPU, synthetic channels, OpenDomainQA): decompose the frozen penalty (0.02) ask-to-stop flips.
For each draw where plug-in asks and the penalty stops: avoided harmful ask (true ask risk > true stop risk; stopping gains) vs suppressed
beneficial ask (true ask risk < true stop risk; stopping loses). Also: how often plug-in asks wrongly in total (over-asks), and an exact-channel
control (Kh = Kt) to separate sampling error (finite n) from systematic misspecification. Mean over draws, per 1,000 draws. No tuning."""
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from precheck_round5 import TEST, chan, estimate  # noqa: E402
from rclarify.adapters.regretbench import load  # noqa: E402
from rclarify.channels import Question, ReplyChannel  # noqa: E402
from rclarify.one_step import ask_risk, bayes_mu, controller, decide, stop_risk  # noqa: E402

LAM = 0.02
if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/OpenDomainQA/test")
    for p in ("truthful", "p70_20", "p50_30"):
        for n in (10, 50, None):                                   # None = exact forecast (control)
            rng = np.random.default_rng(1300 + (n or 0)); c = defaultdict(float); N = 0
            for task, labels in tasks:
                k = min(2, len(labels)); loss = task.loss_matrix(); nh = len(task.hypotheses)
                for _ in range(2):
                    b = rng.dirichlet(np.full(nh, 2.0))
                    qs = [Question(l, task.questions[i].cost, f"q{i}") for i, l in enumerate(labels[:k])]
                    Kt = [chan(p, TEST[p], q) for q in qs]
                    Kh = Kt if n is None else [estimate(K, n, rng) for K in Kt]
                    mu = [bayes_mu(b, ReplyChannel(0.8, 0.0).matrix(q), loss) for q in qs]
                    rs, _a = stop_risk(b, loss)
                    est = [ask_risk(b, Kh[i], mu[i], loss, qs[i].cost) for i in range(k)]
                    tru = [ask_risk(b, Kt[i], mu[i], loss, qs[i].cost) for i in range(k)]
                    pl = decide(b, loss, qs, est); pe = decide(b, loss, qs, [r + LAM for r in est]); N += 1
                    if pl.action == "ask":
                        adv = rs - tru[pl.question]                 # true benefit of the plug-in's ask (positive = asking helps)
                        c["plug_asks"] += 1
                        if adv < 0: c["plug_overask"] += 1; c["overask_loss"] += -adv
                        if pe.action == "stop":
                            c["flips"] += 1
                            if adv < 0: c["avoided_harmful"] += 1; c["gain_avoided"] += -adv
                            else: c["suppressed_benef"] += 1; c["loss_suppressed"] += adv
                            c["est_adv_flipped"] += rs - est[pl.question]; c["true_adv_flipped"] += adv
            f = lambda x: 1000 * x / N
            fl = max(c["flips"], 1)
            print(f"{p:9s} n={str(n):4s} plug asks {f(c['plug_asks']):6.1f} over-asks {f(c['plug_overask']):5.1f} | flips {f(c['flips']):5.1f}: "
                  f"avoided harmful {f(c['avoided_harmful']):5.1f} (gain {f(c['gain_avoided']):6.2f}), suppressed beneficial {f(c['suppressed_benef']):5.1f} (loss {f(c['loss_suppressed']):6.2f}) | "
                  f"net {f(c['gain_avoided'] - c['loss_suppressed']):+6.2f} | mean est adv {c['est_adv_flipped']/fl:+.4f} true adv {c['true_adv_flipped']/fl:+.4f}")
