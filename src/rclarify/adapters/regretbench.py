"""RegretBench ProductRecommendation -> controlled one-question task (CONTROLLED MODIFICATION).

Each record already lists 2-4 candidate intents and 1-4 clarification facets. In the controlled track
the intent set is DISCLOSED to every method (it is not native RegretBench performance). Actions: one
representative item per intent (first item in its list), plus defer. Loss is exact: an action succeeds
iff its item is in the true intent's item list (items shared across intents are handled exactly).
Questions: one per facet (<= 3 kept; records with 4 facets are excluded); each facet partitions the intents
into 2-4 values. The truthful value per intent is evaluator-side (``question_labels`` in PrivateTruth).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from ..schemas import PrivateTruth, PublicQuestion, PublicTask

DEFER_LOSS = 0.25
QUESTION_COST = 0.05


def _items(it: dict) -> list[str]:
    return [x.strip() for x in it["slots"].get("answer_aliases", "").split("|") if x.strip()]


def norm_prompt(p: str) -> str:
    return re.sub(r"\W+", " ", p.lower()).strip()


def build(j: dict, *, cost: float = QUESTION_COST, defer_loss: float = DEFER_LOSS):
    """Return (PublicTask, labels) or (None, reason). ``labels[q][theta]`` = truthful value index."""
    I, V = j["intents"], j["latent_variables"]
    if not 2 <= len(I) <= 8:
        return None, "intent_count"
    if not 1 <= len(V) <= 3:
        return None, "too_many_facets"
    keys = {tuple(it["slots"].get(v["variable_id"]) for v in V) for it in I}
    if len(keys) < len(I):
        return None, "facets_do_not_identify_intent"
    items = [_items(it) for it in I]
    if any(not x for x in items):
        return None, "empty_item_list"
    actions = tuple(x[0] for x in items)
    loss = [[0.0 if actions[a] in items[t] else 1.0 for t in range(len(I))] for a in range(len(I))]
    loss.append([defer_loss] * len(I))
    qs, labels = [], []
    for v, rq in zip(V, j["reference_questions"] + [{}] * len(V)):
        vals = sorted({str(it["slots"].get(v["variable_id"])) for it in I})
        labels.append(tuple(vals.index(str(it["slots"].get(v["variable_id"]))) for it in I))
        qs.append(PublicQuestion(rq.get("text") or v.get("description", ""), tuple(vals), cost))
    task = PublicTask(j["cig_id"], "fam_" + norm_prompt(j["prompt"])[:60], "ambiguous", j["prompt"], actions,
                      tuple(it["description"] for it in I), tuple([1.0 / len(I)] * len(I)),
                      tuple(map(tuple, loss)), tuple(qs))
    return task, labels


def load(root: Path):
    """All buildable tasks and a dict of exclusion reasons."""
    ok, why = [], {}
    for p in sorted(Path(root).glob("*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        try:
            t, lab = build(j)
        except ValueError:                                  # e.g. a facet with more than 4 reply values
            t, lab = None, "invalid_schema"
        if t is None:
            why[j["cig_id"]] = lab
        else:
            ok.append((t, lab))
    return ok, why


def private_truth(task: PublicTask, labels, theta: int, true_channels, persona: str = "synthetic") -> PrivateTruth:
    return PrivateTruth(task.task_id, theta, persona, tuple(true_channels), tuple(labels))
