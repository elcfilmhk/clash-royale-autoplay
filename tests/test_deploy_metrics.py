from autoplay.runner import Runner


def test_match_deploys_count_confirmations_not_attempts():
    runner = Runner.__new__(Runner)
    runner.deploys = 0
    runner.deploy_attempts = 31
    runner.played_by = {
        "hand": 19,
        "elixir": 3,
        "retried": 4,
        "gaveup": 2,
        "unknown": 0,
        "unaffordable": 2,
    }
    runner.deploy_rejections = {
        "card_rest": 7,
        "learned_floor": 3,
        "affordability_margin": 4,
        "selection_failed": 2,
    }
    runner.deploy_report()
    assert runner.deploys == 22
    assert runner.deploy_attempts == 31
    assert sum(runner.deploy_rejections.values()) == 16
