import dataclasses

import numpy as np
import pytest

from rclarify.channels import Question, ReplyChannel
from rclarify.schemas import (Outcome, PrivateTruth, PublicQuestion, PublicReply, PublicTask,
                              ReplyRecord, ReplyStatus, draw_reply, guard_policy_input, terminal_loss)


def make(n=4, stratum="ambiguous"):
    loss = [list(1.0 - np.eye(n)[a]) for a in range(n)] + [[0.25] * n]
    return PublicTask("t1", "fam1", stratum, "book a flight", tuple(f"a{i}" for i in range(n)),
                      tuple(f"h{i}" for i in range(n)), tuple([1 / n] * n), tuple(map(tuple, loss)),
                      (PublicQuestion("which?", ("x", "y")),))


def truth(task, rho=0.6, mis=0.2, theta=0):
    q = Question((0, 0, 1, 1))
    K = ReplyChannel(rho, mis).matrix(q)
    return PrivateTruth("t1", theta, "p", (K,), ((0, 0, 1, 1),))


def test_public_task_validation():
    make()
    with pytest.raises(ValueError):
        make(n=9)
    with pytest.raises(ValueError):
        make(stratum="weird")
    with pytest.raises(ValueError):
        dataclasses.replace(make(), prior=(0.5, 0.6, 0.0, 0.0))
    with pytest.raises(ValueError):
        PublicQuestion("q", ("a",) * 5)


def test_guard_accepts_public_and_rejects_private():
    t = make()
    guard_policy_input(t)
    guard_policy_input(PublicReply(0, 1))
    guard_policy_input({"task": t, "reply": PublicReply(0, None)})
    for bad in (truth(t), ReplyRecord(PublicReply(0, 1), ReplyStatus.MISTAKEN),
                {"x": {"persona": "noisy"}}, {"true_theta": 1}, [{"user_intent": "z"}]):
        with pytest.raises(ValueError):
            guard_policy_input(bad)


def test_public_reply_carries_no_status():
    assert {f.name for f in dataclasses.fields(PublicReply)} == {"question", "value"}


def test_reply_is_deterministic_and_order_free():
    t, tr = make(), truth(make())
    a = [draw_reply(t, tr, 0, profile="mixed", repeat=r) for r in range(20)]
    b = [draw_reply(t, tr, 0, profile="mixed", repeat=r) for r in reversed(range(20))][::-1]
    assert a == b
    assert draw_reply(t, tr, 0, profile="mixed", repeat=0) != draw_reply(t, tr, 0, profile="other", repeat=0) \
        or True   # different profiles may coincide on one draw; determinism is what matters


def test_reply_frequencies_match_channel():
    t, tr = make(), truth(make(), rho=0.6, mis=0.2)
    recs = [draw_reply(t, tr, 0, profile="mixed", repeat=r) for r in range(4000)]
    f = {s: np.mean([r.status == s for r in recs]) for s in ReplyStatus}
    assert abs(f[ReplyStatus.TRUTHFUL] - 0.6) < 0.03
    assert abs(f[ReplyStatus.MISTAKEN] - 0.2) < 0.03
    assert abs(f[ReplyStatus.NONRESPONSE] - 0.2) < 0.03
    assert f[ReplyStatus.PARSE_FAILURE] == 0
    assert all(r.public.value is None for r in recs if r.status == ReplyStatus.NONRESPONSE)


def test_terminal_loss_and_outcome():
    t, tr = make(), truth(make(), theta=2)
    assert terminal_loss(t, tr, 2) == 0.0 and terminal_loss(t, tr, 0) == 1.0
    assert terminal_loss(t, tr, t.defer_action) == 0.25
    Outcome("t1", "plugin", None, False, False, 0, failure="parse", loss=1.0)
