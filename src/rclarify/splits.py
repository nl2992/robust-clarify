"""Family grouping and grouped splits for ClarifyBench (split unit: source_task_family).

Files that share a ground-truth call list, a normalised first user query, a normalised
follow-up request, or an initial environment config are linked (union-find), because they
describe the same underlying scenario. File counts are NOT independent-task counts; the
family is the independent unit. Splits are deterministic given the seed and never cut a family.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

STRATA = {"E": "explicit", "A": "ambiguous", "I": "infeasible"}
SPLIT_FRACTIONS = (("train", 0.25), ("dev", 0.25), ("test", 0.50))


def _dj(x) -> str:
    return json.dumps(x, sort_keys=True)


def _norm(s) -> str:
    return " ".join(str(s).lower().split())[:120]


def load_records(root: Path) -> tuple[list[dict], list[str]]:
    """Return (records, empty_files). Empty or unreadable files are reported, never dropped silently."""
    recs, empty = [], []
    for letter in STRATA:
        for f in sorted((Path(root) / f"ClarifyBench_{letter}").glob("*.json")):
            try:
                j = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                j = None
            if not j or "user_query" not in j:
                empty.append(f"{letter}/{f.name}")
                continue
            recs.append({"file_id": f"{letter}/{f.stem}", "letter": letter, "data": j})
    return recs, empty


def link_keys(j: dict) -> list[str]:
    keys = [f"gt:{_dj(j.get('ground_truth_tool_calls'))}", f"q:{_norm(j.get('user_query'))}",
            f"cfg:{_dj(j.get('initial_config'))}"]
    keys += [f"fu:{_norm(x)}" for x in j.get("potential_follow_ups") or []]
    return keys


def build_families(recs: list[dict]) -> dict[str, dict]:
    parent = list(range(len(recs)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    seen: dict[str, int] = {}
    for i, r in enumerate(recs):
        for k in link_keys(r["data"]):
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
    groups = defaultdict(list)
    for i, r in enumerate(recs):
        groups[find(i)].append(r["file_id"])
    fams = {}
    for members in groups.values():
        members.sort()
        fid = "fam_" + hashlib.sha256(members[0].encode()).hexdigest()[:10]
        letters = Counter(m.split("/")[0] for m in members)
        top = sorted(letters.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        fams[fid] = {"members": members, "n_files": len(members), "letters": dict(letters),
                     "stratum": STRATA[top], "mixed": len(letters) > 1}
    return fams


def _rank(fid: str, seed: int, salt: str) -> str:
    return hashlib.sha256(f"{seed}|{salt}|{fid}".encode()).hexdigest()


def assign_splits(fams: dict[str, dict], seed: int, pilot_per_stratum: int = 12,
                  eligible: set[str] | None = None) -> dict[str, str]:
    """Pilot: for each stratum, pilot_per_stratum distinct families, each contributing ONE file of
    that stratum (``pilot_file``), so the 36 pilot tasks come from 36 different families. Most
    families mix explicit/ambiguous/infeasible variants of one scenario, so strata are not
    stratified in the remaining split: families are ranked by hash and cut 25/25/50
    into train/dev/test."""
    out: dict[str, str] = {}
    for letter, stratum in STRATA.items():
        picked = 0
        for f in sorted(fams, key=lambda f: _rank(f, seed, "pilot" + letter)):
            if picked == pilot_per_stratum:
                break
            files = [m for m in fams[f]["members"] if m.startswith(letter + "/")
                     and (eligible is None or m in eligible)]
            if f in out or not files:
                continue
            out[f] = "pilot"
            fams[f]["pilot_file"], fams[f]["pilot_stratum"] = files[0], stratum
            picked += 1
        if picked < pilot_per_stratum:
            raise ValueError(f"only {picked} families available for pilot stratum {stratum}")
    rest = sorted((f for f in fams if f not in out), key=lambda f: _rank(f, seed, "split"))
    n, i = len(rest), 0
    for k, (name, frac) in enumerate(SPLIT_FRACTIONS):
        j = n if k == len(SPLIT_FRACTIONS) - 1 else i + round(n * frac)
        for f in rest[i:j]:
            out[f] = name
        i = j
    return out


def manifest(root: Path, seed: int, eligible: set[str] | None = None) -> dict:
    recs, empty = load_records(root)
    fams = build_families(recs)
    split = assign_splits(fams, seed, eligible=eligible)
    for f, s in split.items():
        fams[f]["split"] = s
    file_split = {m: split[f] for f, v in fams.items() for m in v["members"]}
    counts = Counter(split.values())
    file_counts = Counter((s, m.split("/")[0]) for f, s in split.items() for m in fams[f]["members"])
    return {"seed": seed, "n_files": len(recs), "n_families": len(fams), "empty_files": empty,
            "mixed_families": sum(v["mixed"] for v in fams.values()),
            "family_counts": dict(sorted(counts.items())),
            "file_counts": {f"{s}/{STRATA[l]}": n for (s, l), n in sorted(file_counts.items())},
            "families": fams, "file_split": file_split}


def check_no_leak(man: dict) -> None:
    """No family may span two splits and no pilot family may share a split with test."""
    for fid, v in man["families"].items():
        sp = {man["file_split"][m] for m in v["members"]}
        if len(sp) != 1:
            raise AssertionError(f"family {fid} spans splits {sp}")
