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
        "slot_rest": 0,
        "learned_floor": 3,
        "slot_floor": 0,
        "affordability_margin": 4,
        "selection_failed": 2,
    }
    runner.deploy_report()
    assert runner.deploys == 22
    assert runner.deploy_attempts == 31
    assert sum(runner.deploy_rejections.values()) == 16


def test_low_confidence_floor_is_keyed_by_slot_not_guessed_name():
    runner = Runner.__new__(Runner)
    runner._card_rest = {}
    runner._name_need = {"Minions": 8.0}
    runner._slot_rest = {}
    runner._slot_need = {2: 7.0}
    card = {"slot": 2, "name": "Minions", "cost": 3, "low_conf": True}
    assert runner._deploy_block_reason(card, 6.0) == "slot_floor"
    runner._slot_need = {}
    assert runner._deploy_block_reason(card, 6.0) is None
