"""pascal(n): the first n rows of Pascal's triangle. Domain: n >= 1.

(D) row r, entry c is the binomial coefficient C(r, c).
"""

import math

from hypothesis import strategies as st

ARGS = st.tuples(st.integers(1, 30))


def check(args, out):
    (n,) = args
    expected = [[math.comb(r, c) for c in range(r + 1)] for r in range(n)]
    assert out == expected, "not the first n rows of Pascal's triangle"
