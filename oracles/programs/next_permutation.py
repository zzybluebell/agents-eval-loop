"""next_permutation(perm): the lexicographically next permutation of perm's elements.

Domain: distinct ints, not in fully descending order (that one has no successor).
(D) list every permutation in lexicographic order and take the one after perm (<= 7 elements).
"""

from itertools import permutations

from hypothesis import strategies as st

ARGS = st.tuples(st.lists(st.integers(-20, 20), unique=True, min_size=2, max_size=7).filter(
    lambda p: p != sorted(p, reverse=True)))


def check(args, out):
    (perm,) = args
    ordered = sorted(permutations(perm))
    expected = list(ordered[ordered.index(tuple(perm)) + 1])
    assert out == expected, f"expected {expected}"
