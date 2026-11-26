"""max_sublist_sum(arr): the largest sum of a contiguous sublist (the empty sublist counts, sum 0).

(D) the docstring's own definition: max(sum(arr[i:j]) for 0 <= i <= j <= len(arr)).
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.lists(st.integers(-50, 50), max_size=30))


def check(args, out):
    (arr,) = args
    expected = max(sum(arr[i:j]) for i in range(len(arr) + 1) for j in range(i, len(arr) + 1))
    assert out == expected, f"expected {expected}"
