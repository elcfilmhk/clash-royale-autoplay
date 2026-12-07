from tools.test_league import run_all


def test_league_acceptance_suite():
    assert run_all() == 0
