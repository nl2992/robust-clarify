"""Compare forecaster output with human replies and benchmark labels on the human pack; relate s_hat to human uncertainty."""
import csv, json, sys
from pathlib import Path
import numpy as np
from scipy import stats
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from rclarify.reliability import s_hat  # noqa: E402
D = ROOT / "experiments/human_reply_pack"; model = sys.argv[1]
F = json.loads((ROOT / f"experiments/llm_dev/pack_forecast_{model}.json").read_text(encoding="utf-8"))["items"]
H = json.loads((D / "human_channel.json").read_text(encoding="utf-8")); key = json.loads((D / "key.json").read_text(encoding="utf-8"))
unsure = {}
for p in (D / "ratings").glob("*.csv"):
    for r in csv.DictReader(open(p, encoding="utf-8")): unsure.setdefault(r["item_id"], []).append(int(r["unsure"]))
rows = []
for iid, f in F.items():
    h = H[iid]; vals = [str(i) for i in range(key[iid]["n_values"])]
    samp = [[("__invalid__" if s == "__invalid__" else str(vals.index(s)) if s in vals else s) for s in f["samples"]]]
    ss = s_hat([f["samples"]], list({s for s in f["samples"] if s != "__invalid__"}) or ["x"])  # disagreement-only proxy (valid set = observed values)
    disagree = 1 - max(f["samples"].count(s) for s in set(f["samples"])) / len(f["samples"])
    hum = h["replies"]; consensus = hum[0] if len(set(hum)) == 1 else None
    rows.append({"id": iid, "split": h["split"], "mode": f["mode"], "null": f["null"], "dis": disagree, "truthful": h["truthful"],
                 "human_agree": len(set(hum)) == 1, "consensus": consensus, "unsure": float(np.mean(unsure[iid])), "hum": hum})
n = len(rows); print("items", n, "parse null rate", round(float(np.mean([r["null"] for r in rows])), 3))
print("forecast mode == benchmark truthful:", round(float(np.mean([r["mode"] == r["truthful"] for r in rows])), 3))
agr = [r for r in rows if r["consensus"] is not None]
print(f"forecast mode == human consensus (n={len(agr)} items where raters agree):", round(float(np.mean([r["mode"] == r["consensus"] for r in agr])), 3))
print("human consensus == benchmark truthful:", round(float(np.mean([r["consensus"] == r["truthful"] for r in agr])), 3))
mean_h = float(np.mean([np.mean([x == r["mode"] for x in r["hum"]]) for r in rows])); print("mean fraction of human replies equal to forecast mode:", round(mean_h, 3))
maj = np.bincount([r["mode"] for r in rows], minlength=4) / n; print("forecast mode distribution", maj.round(2).tolist())
base = np.mean([max(np.mean([x == c for x in r["hum"]]) for c in (0,)) for r in rows]); print("baseline always-option-0 equals human reply:", round(float(base), 3))
for name, y in (("human unsure rate", [r["unsure"] for r in rows]), ("human raters disagree", [0 if r["human_agree"] else 1 for r in rows]),
                ("human reply != benchmark label", [float(np.mean([x != r["truthful"] for x in r["hum"]])) for r in rows])):
    rho, p = stats.spearmanr([r["dis"] for r in rows], y)
    print(f"Spearman(forecast disagreement, {name}) = {rho:+.2f} (p={p:.2f})")
