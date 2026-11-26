"""kth(arr, k): the kth-lowest element of arr, 0-based. Domain: a non-empty list, 0 <= k < len(arr).

(D) the docstring's own definition: sorted(arr)[k]. Duplicates are common on purpose.
"""

from hypothesis import strategies as st

ARGS = st.lists(st.integers(-20, 20), min_size=1, max_size=30).flatmap(
    lambda arr: st.tuples(st.just(arr), st.integers(0, len(arr) - 1)))


def check(args, out):
    arr, k = args
    assert out == sorted(arr)[k], f"expected {sorted(arr)[k]}"
