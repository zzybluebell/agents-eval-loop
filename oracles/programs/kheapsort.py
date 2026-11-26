"""kheapsort(arr, k): the elements of arr in sorted order (as a generator).

Domain: distinct ints, each at most k places from its sorted position. Inputs are built that
way: sort, then shuffle inside consecutive blocks of k + 1 elements.
(P) the output is non-decreasing and has exactly the input's elements.
"""

from collections import Counter

from hypothesis import strategies as st


@st.composite
def _almost_sorted(draw):
    values = sorted(draw(st.lists(st.integers(-100, 100), unique=True, max_size=25)))
    k = draw(st.integers(0, len(values)))
    arr = []
    for i in range(0, len(values), k + 1):
        arr += draw(st.permutations(values[i:i + k + 1]))
    return arr, k


ARGS = _almost_sorted()


def check(args, out):
    arr, _ = args
    out = list(out)
    assert all(x <= y for x, y in zip(out, out[1:])), "not sorted"
    assert Counter(out) == Counter(arr), "not the same elements as the input"
