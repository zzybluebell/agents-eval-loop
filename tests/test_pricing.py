import pytest

from agent import pricing


def test_estimate_counts_every_token_kind():
    usage = {"claude-sonnet-5-5": {"inputTokens": 1_000_000, "outputTokens": 1_000_000,
                                   "cacheReadInputTokens": 1_000_000, "cacheCreationInputTokens": 1_000_000}}
    usd, unknown = pricing.estimate(usage)
    assert usd == pytest.approx(2.00 + 10.00 + 0.10 + 2.50) and unknown == []


def test_decorated_ids_match_and_unknown_models_are_reported():
    usd, unknown = pricing.estimate({"claude-opus-5-5[1m]": {"outputTokens": 1_000_000},
                                     "claude-mystery-9": {"outputTokens": 5}})
    assert usd == pytest.approx(20.0) and unknown == ["claude-mystery-9"]
