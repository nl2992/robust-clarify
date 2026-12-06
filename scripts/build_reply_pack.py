"""Build a blinded human-rating pack: each item asks a rater to answer one clarification question AS a user with a given hidden goal.
Ratings give the independent evaluator channel (the reply a person actually gives, including mistakes), replacing the synthetic profiles.
Output: experiments/human_reply_pack/items.csv (rater sheet, no labels) and key.json (evaluator-side truthful value indices; never shown to raters).
Splits: dev families (hash bucket 0, for calibrating the reliability signal) and test families (bucket 1). Item order is shuffled with a fixed seed.
"""
import csv, json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
from precheck_round2 import family_bucket  # noqa: E402
from rclarify.adapters.regretbench import load, norm_prompt  # noqa: E402

N_DEV, N_TEST = 12, 36

if __name__ == "__main__":
    tasks, _ = load(ROOT / "external/RegretBench/data/ProductRecommendation/test")
    rnd = random.Random(2027)
    by = {0: [], 1: []}
    seen = set()
    for t, lab in tasks:
        usable = all(norm_prompt(h) != norm_prompt(t.query) and len(h.split()) >= 4 for h in t.hypotheses)   # a person must be able to tell the goals apart
        if len(lab) >= 1 and usable and t.family_id not in seen:
            seen.add(t.family_id); by[family_bucket(t.family_id)].append((t, lab))
    pick = [("dev", x) for x in rnd.sample(by[0], N_DEV)] + [("test", x) for x in rnd.sample(by[1], N_TEST)]
    items, key = [], {}
    for split, (t, lab) in pick:
        q = t.questions[0]
        for th, hyp in enumerate(t.hypotheses):
            iid = f"{split[0]}{len(items):04d}"
            items.append({"item_id": iid, "request": t.query, "your_hidden_goal": hyp[:400], "question_asked": q.text,
                          "options": " | ".join(f"{i}: {v}" for i, v in enumerate(q.answer_values)), "reply_number": "", "unsure_0_or_1": ""})
            key[iid] = {"split": split, "task": t.task_id, "family": t.family_id, "theta": th, "truthful_value": lab[0][th], "n_values": len(q.answer_values)}
    rnd.shuffle(items)
    out = ROOT / "experiments/human_reply_pack"; out.mkdir(parents=True, exist_ok=True)
    with open(out / "items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(items[0])); w.writeheader(); w.writerows(items)
    (out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    (out / "README_raters.txt").write_text(
        "Rater instructions\n------------------\nFor each row, imagine you are the user who sent 'request' and whose real goal is 'your_hidden_goal'.\n"
        "An assistant has asked 'question_asked'. Type in 'reply_number' the number of the option you would honestly pick.\n"
        "If you would not know or none fits, still pick the closest number and put 1 in 'unsure_0_or_1'. Answer quickly and naturally (about 20 seconds per row).\n"
        "Do not look anything up and do not discuss rows with other raters. Do not edit other columns.\n", encoding="utf-8")
    print(len(items), "items;", sum(1 for k in key.values() if k["split"] == "dev"), "dev,", sum(1 for k in key.values() if k["split"] == "test"), "test")
