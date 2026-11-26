"""powerset(arr): every subset of arr, each exactly once. Domain: distinct elements.

(P) 2**n results, each made only of arr's elements without repeats, no subset twice.
The docstring does not fix the order of subsets, so L2a ignores order; the differential
test still compares with the reference's exact output, as the original tests do.
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.lists(st.integers(0, 50), unique=True, max_size=8))


def check(args, out):
    (arr,) = args
    assert isinstance(out, list) and len(out) == 2 ** len(arr), f"expected {2 ** len(arr)} subsets"
    as_sets = [frozenset(s) for s in out]
    assert all(len(s) == len(f) and f <= set(arr) for s, f in zip(out, as_sets)), "not a subset of arr"
    assert len(set(as_sets)) == len(as_sets), "a subset appears twice"
