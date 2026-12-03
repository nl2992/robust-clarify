import numpy as np
import pytest
from rclarify.adapters.regretbench import load
from rclarify.llm_forecast import BudgetExceeded, CallLedger, build_prompt, forecast_question, parse_reply, seed_for
from rclarify.schemas import PrivateTruth, PublicTask
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "external/RegretBench/data/ProductRecommendation/test"


class Fake:
    name = "fake"

    def __init__(self, outs):
        self.outs, self.i, self.prompts = outs, 0, []

    def generate(self, prompt, seed):
        self.prompts.append(prompt); o = self.outs[self.i % len(self.outs)]; self.i += 1
        return o


@pytest.fixture(scope="module")
def task():
    if not DATA.exists():
        pytest.skip("RegretBench data not present")
    return load(DATA)[0][0][0]


def test_parse_reply():
    assert parse_reply('{"reply": 1}', 3) == 1
    assert parse_reply('thinking... {"reply": 2.0} done', 3) == 2
    assert parse_reply('{"reply": 5}', 3) is None
    assert parse_reply('{"reply": true}', 3) is None
    assert parse_reply("no json", 3) is None
    assert parse_reply('{"reply": "1"}', 3) is None
    assert parse_reply("", 3) is None


def test_forecast_rows_and_ledger(task):
    nv = len(task.questions[0].answer_values); nt = len(task.hypotheses)
    led = CallLedger(cap=nt * 5, role="dev", split="dev")
    f = forecast_question(task, 0, Fake(['{"reply": 0}']), led, m=5)
    assert f.K.shape == (nt, nv + 1) and np.allclose(f.K.sum(axis=1), 1)
    assert led.used == nt * 5 and f.s_hat == 0.0 and f.n_invalid == 0


def test_unparseable_is_null_and_counts_toward_signal(task):
    nt = len(task.hypotheses); nv = len(task.questions[0].answer_values)
    led = CallLedger(cap=nt * 5, role="dev", split="dev")
    f = forecast_question(task, 0, Fake(["garbage"]), led, m=5)
    assert np.allclose(f.K[:, nv], 1.0) and f.s_hat == pytest.approx(0.5)


def test_hard_cap_raises(task):
    led = CallLedger(cap=3, role="dev", split="dev")
    with pytest.raises(BudgetExceeded):
        forecast_question(task, 0, Fake(['{"reply": 0}']), led, m=5)
    assert led.used == 3


def test_prompts_contain_no_private_fields(task):
    b = Fake(['{"reply": 0}']); led = CallLedger(cap=100, role="dev", split="dev")
    forecast_question(task, 0, b, led, m=2)
    for p in b.prompts:
        for bad in ("persona", "true_theta", "rho", "mislead", "truthful"):
            assert bad not in p.lower()


def test_private_object_rejected(task):
    truth = PrivateTruth(task.task_id, 0, "p", (), ())
    with pytest.raises(ValueError):
        build_prompt(truth, task.questions[0], 0, 0)    # type: ignore[arg-type]


def test_seeds_deterministic_and_distinct():
    assert seed_for("t", 0, 1, 2) == seed_for("t", 0, 1, 2)
    assert len({seed_for("t", 0, th, j) for th in range(4) for j in range(5)}) == 20
