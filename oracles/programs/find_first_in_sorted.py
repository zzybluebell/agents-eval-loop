"""find_first_in_sorted(arr, x): the lowest index i with arr[i] == x, or -1. Domain: sorted ints.

(D) definition: arr.index(x) when x is present, otherwise -1. Duplicates are common on purpose.
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.lists(st.integers(-20, 20), max_size=30).map(sorted), st.integers(-25, 25))


def check(args, out):
    arr, x = args
    expected = arr.index(x) if x in arr else -1
    assert type(out) is int and out == expected, f"expected {expected}"
