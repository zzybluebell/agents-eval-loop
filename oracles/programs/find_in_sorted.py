"""find_in_sorted(arr, x): an index i with arr[i] == x, or -1 if x is not in arr. Domain: sorted ints.

(P) when x is present, the answer is a valid index holding x; otherwise it is exactly -1.
With duplicates several indices are right, so the differential test accepts any of them.
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.lists(st.integers(-20, 20), max_size=30).map(sorted), st.integers(-25, 25))


def _valid(args, out):
    arr, x = args
    if x in arr:
        return type(out) is int and 0 <= out < len(arr) and arr[out] == x
    return out == -1


def check(args, out):
    assert _valid(args, out), f"{out!r} is not a valid answer"


def same(got, want, args):
    return _valid(args, got)
