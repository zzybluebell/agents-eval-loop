"""sieve(max): all primes up to and including max. Domain: max >= 1.

(D) definition: every n in 2..max that no d in 2..sqrt(n) divides, in increasing order.
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.integers(1, 1000))


def _is_prime(n):
    return n >= 2 and all(n % d for d in range(2, int(n**0.5) + 1))


def check(args, out):
    (limit,) = args
    expected = [n for n in range(2, limit + 1) if _is_prime(n)]
    assert out == expected, "not exactly the primes up to max, in order"
