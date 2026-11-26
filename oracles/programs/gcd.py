"""gcd(a, b): the greatest int that divides both a and b. Domain: a, b >= 0, not both 0.

(P) the result divides a and b.
(D) on small inputs, no larger number divides both.
"""

from hypothesis import strategies as st

SMALL = 300
ARGS = st.one_of(
    st.tuples(st.integers(0, SMALL), st.integers(0, SMALL)),
    st.tuples(st.integers(0, 10**12), st.integers(0, 10**12)),
).filter(lambda ab: ab != (0, 0))


def check(args, out):
    a, b = args
    assert isinstance(out, int) and out > 0, "not a positive int"
    assert a % out == 0 and b % out == 0, "not a common divisor"
    if max(a, b) <= SMALL:
        larger = [d for d in range(out + 1, max(a, b) + 1) if a % d == 0 and b % d == 0]
        assert not larger, f"{larger[-1]} is a larger common divisor"
