from tools.test_belief import run_all


def test_belief_acceptance_suite():
    assert run_all(n_matches=12) == 0
