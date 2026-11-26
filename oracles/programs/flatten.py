"""flatten(arr): the non-list objects of a nested list, left to right. Domain: no containment cycles.

(D) definition: a depth-first, left-to-right walk that keeps everything that is not a list.
"""

from hypothesis import strategies as st

_NESTED = st.recursive(st.integers(-9, 9), lambda inner: st.lists(inner, max_size=4), max_leaves=25)
ARGS = st.tuples(st.lists(_NESTED, max_size=5))


def _leaves(value):
    if not isinstance(value, list):
        return [value]
    return [leaf for item in value for leaf in _leaves(item)]


def check(args, out):
    (arr,) = args
    assert list(out) == _leaves(arr), f"expected {_leaves(arr)}"
