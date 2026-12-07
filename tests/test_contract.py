from tools.test_contract import run_all


def test_contract_acceptance_suite():
    assert run_all() == 0
