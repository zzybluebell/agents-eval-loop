"""bitcount(n): the number of 1-bits in the binary encoding of n. Domain: n >= 0.

(D) definition: count the '1' characters of n written in binary.
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.integers(min_value=0, max_value=2**64))


def check(args, out):
    (n,) = args
    assert out == bin(n).count("1"), f"expected {bin(n).count('1')} one-bits"
