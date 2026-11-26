"""lis(arr): the length of the longest strictly increasing subsequence. Domain: distinct ints.

(P) 0 for an empty list, otherwise between 1 and len(arr).
(D) for lists of at most 8 elements, compare with an exhaustive search over all subsequences.
"""

from itertools import combinations

from hypothesis import strategies as st

EXHAUSTIVE = 8
ARGS = st.one_of(
    st.tuples(st.lists(st.integers(-50, 50), unique=True, max_size=EXHAUSTIVE)),
    st.tuples(st.lists(st.integers(-10**6, 10**6), unique=True, max_size=40)),
)


def _longest(arr):
    increasing = (len(c) for r in range(len(arr) + 1) for c in combinations(arr, r)
                  if all(x < y for x, y in zip(c, c[1:])))
    return max(increasing, default=0)


def check(args, out):
    (arr,) = args
    assert type(out) is int, "not an int"
    assert (out == 0) == (not arr) and 0 <= out <= len(arr), "length out of range"
    if len(arr) <= EXHAUSTIVE:
        assert out == _longest(arr), f"longest increasing subsequence has length {_longest(arr)}"
