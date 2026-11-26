"""subsequences(a, b, k): every length-k ascending sequence of ints from range(a, b).

Domain: k >= 1 (a positive int); a and b any ints (an empty range gives []).
(D) exactly the k-combinations of range(a, b), each ascending; L2a ignores the order of the
list, the differential test compares with the reference's exact output.
"""

from itertools import combinations

from hypothesis import strategies as st

ARGS = st.tuples(st.integers(-5, 10), st.integers(-5, 15), st.integers(1, 5))


def check(args, out):
    a, b, k = args
    expected = {tuple(c) for c in combinations(range(a, b), k)}
    assert isinstance(out, list) and len(out) == len(expected), f"expected {len(expected)} sequences"
    assert {tuple(s) for s in out} == expected, "not exactly the ascending k-sequences"
