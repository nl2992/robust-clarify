import numpy as np

from rclarify.answerability import GroupedRAVoI, UserTypePrior, carried_prior, evaluate_grouped, population_prior
from rclarify.channels import Question
from rclarify.sandbox import binary_problem, skewed_prior


def _problem():
    P = binary_problem(high_stakes=(3,), abstain_cost=15.0, cond_k=(2,), cond_cost=3.0)
    P.questions = [Question(tuple((th & 1) + 2 * ((th >> 1) & 1) for th in range(8)), 2.0, "open")] + list(P.questions)
    return P


def test_null_on_one_group_leaves_independent_group_unchanged():
    P = _problem()
    ag = GroupedRAVoI(P, (0, 1, 1, 1), UserTypePrior(2, rho=0.0), skewed_prior(8, 0.5), depth=1)
    W, _ = ag.initial_state()
    W1, pr = ag.update(W, 0, P.questions[0].n_answers)
    assert np.isclose(ag.mean_s(W1)[1], ag.mean_s(W)[1]) and ag.mean_s(W1)[0] < ag.mean_s(W)[0]
    assert np.allclose(ag.marginal(W1), ag.marginal(W)) and np.isclose(pr, 1 - ag.mean_s(W)[0])


def test_shared_prior_moves_all_groups_together():
    ag = GroupedRAVoI(_problem(), (0, 1, 1, 1), UserTypePrior(2, rho=1.0), skewed_prior(8, 0.5), depth=1)
    W, _ = ag.initial_state()
    W1, _ = ag.update(W, 0, 4)
    m = ag.mean_s(W1)
    assert np.isclose(m[0], m[1])


def test_carried_prior_and_oracle_point_prior():
    pri = population_prior([((0.95, 0.95), 0.5), ((0.15, 0.9), 0.5)], 2)
    same = carried_prior(pri, (((0, 0), (0, 0)), 0, (0, 0)))
    assert np.allclose(same.w, pri.w) and np.allclose(same.eta_pi, pri.eta_pi)
    post = carried_prior(pri, (((0, 2), (3, 0)), 3, (0, 0)))
    assert post.w @ post.types[:, 0] < pri.w @ pri.types[:, 0] and post.eta_pi[0] > pri.eta_pi[0]
    P = _problem()
    o = evaluate_grouped(GroupedRAVoI(P, (0, 1, 1, 1), UserTypePrior(2, etas=(0.0,), point=(0.9, 0.9)), skewed_prior(8, 0.5), 0),
                         (0.9, 0.9), 0.0)
    assert o.questions == 0
