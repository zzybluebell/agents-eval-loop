"""Our own cost estimate from token counts, as a cross-check on Claude Code's total_cost_usd.

Both are estimates; the provider's bill is authoritative. Budgets are enforced on the
larger of the two.
"""

from __future__ import annotations

from dataclasses import dataclass

PRICES_AS_OF = "2026-11-03"  # Anthropic list prices, claude-api skill model table (cached)


@dataclass(frozen=True)
class Price:  # USD per million tokens
    input: float
    output: float
    cache_read: float
    cache_write_5m: float


PRICES = {
    # Haiku 5.5 cache prices are not listed in the table: assumed 0.1x / 1.25x of input.
    "claude-haiku-5-5": Price(0.10, 0.50, 0.01, 0.125),
    "claude-sonnet-5-5": Price(2.00, 10.00, 0.10, 2.50),
    "claude-opus-5-5": Price(4.00, 20.00, 0.20, 5.00),
}


def estimate(model_usage: dict) -> tuple[float, list[str]]:
    """(USD, models without a known price) from Claude Code's modelUsage map."""
    total, unknown = 0.0, []
    for model, usage in model_usage.items():
        price = _price_for(model)
        if price is None:
            unknown.append(model)
            continue
        total += (usage.get("inputTokens", 0) * price.input
                  + usage.get("outputTokens", 0) * price.output
                  + usage.get("cacheReadInputTokens", 0) * price.cache_read
                  + usage.get("cacheCreationInputTokens", 0) * price.cache_write_5m) / 1_000_000
    return total, unknown


def _price_for(model: str) -> Price | None:
    """Match exact IDs and decorated ones such as 'claude-sonnet-5-5[1m]'."""
    for model_id, price in PRICES.items():
        if model == model_id or model.startswith(model_id + "["):
            return price
    return None
