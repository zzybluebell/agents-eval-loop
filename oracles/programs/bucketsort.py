"""bucketsort(arr, k): the elements of arr in sorted order. Domain: every x in arr has 0 <= x < k.

(P) the output is non-decreasing and has exactly the input's elements, duplicates included.
"""

from collections import Counter

from hypothesis import strategies as st

ARGS = st.integers(1, 30).flatmap(
    lambda k: st.tuples(st.lists(st.integers(0, k - 1), max_size=40), st.just(k)))


def check(args, out):
    arr, _ = args
    assert isinstance(out, list), "not a list"
    assert all(x <= y for x, y in zip(out, out[1:])), "not sorted"
    assert Counter(out) == Counter(arr), "not the same elements as the input"
