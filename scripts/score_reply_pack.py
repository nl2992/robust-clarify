"""Score human rating files against the evaluator-side key. Usage: python scripts/score_reply_pack.py ratings_A.csv ratings_B.csv
Reports per rater: items, accuracy (reply == truthful value), unsure rate; between raters: agreement and Cohen kappa; by split (dev/test).
Writes experiments/human_reply_pack/human_channel.json: per split, the per-item majority/first reply and mistaken-reply rate, used as the evaluator channel."""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "experiments/human_reply_pack"

def kappa(a, b, k):
    n = len(a)
    if n == 0: return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in range(k))
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")

if __name__ == "__main__":
    key = json.loads((D / "key.json").read_text(encoding="utf-8"))
    R = defaultdict(dict)
    for p in sys.argv[1:]:
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if r["item_id"] not in key: raise SystemExit(f"unknown item {r['item_id']} in {p}")
            R[r["rater"]][r["item_id"]] = (int(r["reply_number"]) - 0, int(r["unsure"]))
    for who, d in R.items():
        for iid, (y, u) in d.items():
            if not 0 <= y < key[iid]["n_values"]: raise SystemExit(f"{who} {iid}: reply {y} out of range")
        for split in ("dev", "test"):
            ids = [i for i in d if key[i]["split"] == split]
            if ids: print(f"{who:8s} {split:4s} n={len(ids):3d} accuracy={sum(d[i][0] == key[i]['truthful_value'] for i in ids)/len(ids):.2f} unsure={sum(d[i][1] for i in ids)/len(ids):.2f}")
    names = list(R)
    if len(names) >= 2:
        a, b = R[names[0]], R[names[1]]; both = sorted(set(a) & set(b))
        print(f"agreement {names[0]} vs {names[1]}: n={len(both)} raw={sum(a[i][0]==b[i][0] for i in both)/max(1,len(both)):.2f} kappa={kappa([a[i][0] for i in both],[b[i][0] for i in both],4):.2f}")
    out = {}
    for iid in key:
        reps = [R[w][iid][0] for w in R if iid in R[w]]
        if reps: out[iid] = {"split": key[iid]["split"], "replies": reps, "truthful": key[iid]["truthful_value"], "mistaken_rate": sum(r != key[iid]["truthful_value"] for r in reps) / len(reps)}
    (D / "human_channel.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("wrote", len(out), "items")
