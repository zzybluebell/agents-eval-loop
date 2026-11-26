"""knapsack(capacity, items): the best total value of items whose total weight fits the capacity.

Domain: capacity >= 0; items are (weight, value) pairs with weight >= 1, value >= 0.
(D) exhaustive search over every subset of at most 8 items.
"""

from itertools import combinations

from hypothesis import strategies as st

ARGS = st.tuples(st.integers(0, 60), st.lists(st.tuples(st.integers(1, 30), st.integers(0, 50)), max_size=8))


def _best(capacity, items):
    return max(sum(v for _, v in chosen) for r in range(len(items) + 1)
               for chosen in combinations(items, r) if sum(w for w, _ in chosen) <= capacity)


def check(args, out):
    capacity, items = args
    assert out == _best(capacity, items), f"expected {_best(capacity, items)}"
