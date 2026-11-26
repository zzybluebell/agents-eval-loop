"""get_factors(n): the prime factors of n, sorted, with repetition. Domain: n >= 1.

(P) the list is sorted, every element is prime, and their product is n (so get_factors(1) == []).
"""

import math

from hypothesis import strategies as st

ARGS = st.tuples(st.integers(1, 10**6))


def _is_prime(n):
    return n >= 2 and all(n % d for d in range(2, int(n**0.5) + 1))


def check(args, out):
    (n,) = args
    assert isinstance(out, list), "not a list"
    assert all(x <= y for x, y in zip(out, out[1:])), "not sorted"
    assert all(_is_prime(f) for f in out), "contains a non-prime"
    assert math.prod(out) == n, "product is not n"
