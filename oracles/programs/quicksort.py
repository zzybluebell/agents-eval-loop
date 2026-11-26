"""quicksort(arr): the elements of arr in sorted order. Domain: a list of ints.

(P) the output is non-decreasing and has exactly the input's elements, duplicates included.
The small value range makes duplicates common on purpose.
"""

from collections import Counter

from hypothesis import strategies as st

ARGS = st.tuples(st.lists(st.integers(-20, 20), max_size=40))


def check(args, out):
    (arr,) = args
    assert isinstance(out, list), "not a list"
    assert all(x <= y for x, y in zip(out, out[1:])), "not sorted"
    assert Counter(out) == Counter(arr), "not the same elements as the input"
