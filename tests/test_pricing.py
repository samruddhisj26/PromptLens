from backend.services import pricing


def test_known_model_cost():
    cost = pricing.cost_usd("claude-3-5-sonnet-20241022", 1_000_000, 1_000_000)
    assert cost == 3.00 + 15.00


def test_unknown_model_uses_default():
    cost = pricing.cost_usd("unknown-model-xyz", 1_000_000, 0)
    assert cost == 3.00  # default sonnet input price


def test_zero_tokens():
    assert pricing.cost_usd("claude-3-5-sonnet-20241022", 0, 0) == 0.0


def test_haiku_cheaper():
    sonnet = pricing.cost_usd("claude-3-5-sonnet-20241022", 100_000, 100_000)
    haiku = pricing.cost_usd("claude-3-5-haiku-20241022", 100_000, 100_000)
    assert haiku < sonnet
