"""possible_change(coins, total): how many ways to make total from the coin values (order ignored).

Domain: distinct positive coin values; total may be negative (zero ways) or zero (one way).
Small sizes because the reference implementation is exponential.
(D) a "way" is a count for each coin; enumerate the counts coin by coin and count exact hits.
"""

from functools import lru_cache

from hypothesis import strategies as st

ARGS = st.tuples(st.lists(st.integers(1, 20), unique=True, max_size=4), st.integers(-5, 40))


def _ways(coins, total):
    @lru_cache(maxsize=None)
    def count(i, remaining):
        if i == len(coins):
            return int(remaining == 0)
        return sum(count(i + 1, remaining - n * coins[i]) for n in range(max(remaining, -1) // coins[i] + 1))
    return count(0, total)


def check(args, out):
    coins, total = args
    expected = _ways(tuple(coins), total)
    assert out == expected, f"expected {expected}"
