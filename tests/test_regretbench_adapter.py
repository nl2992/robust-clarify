import numpy as np
import pytest

from rclarify.adapters.regretbench import build
from rclarify.schemas import guard_policy_input


def rec(items, slots=({"p": "a"}, {"p": "b"}), n_vars=1):
    return {"cig_id": "c1", "prompt": "Recommend a card", "context": "x",
            "intents": [{"intent_id": f"i{k}", "description": f"d{k}", "slots": {"answer_aliases": "|".join(it), **s}}
                        for k, (it, s) in enumerate(zip(items, slots))],
            "latent_variables": [{"variable_id": "p", "description": "price?"}][:n_vars],
            "reference_questions": [{"text": "What price?"}]}


def test_build_exact_loss_and_public_guard():
    t, labels = build(rec([["x1", "x2"], ["y1"]]))
    guard_policy_input(t)
    L = t.loss_matrix()
    assert L.shape == (3, 2) and np.allclose(L[:2], 1 - np.eye(2)) and np.allclose(L[2], 0.25)
    assert labels == [(0, 1)]


def test_shared_items_give_zero_loss_for_both_intents():
    t, _ = build(rec([["s", "x"], ["s", "y"]]))
    assert t.loss_matrix()[0].tolist() == [0.0, 0.0]          # action 0 = item "s", valid for both


def test_exclusions():
    assert build(rec([["x"], ["y"]], slots=({"p": "a"}, {"p": "a"})))[1] == "facets_do_not_identify_intent"
    r = rec([["x"], ["y"]]); r["latent_variables"] = r["latent_variables"] * 4
    assert build(r)[1] == "too_many_facets"
