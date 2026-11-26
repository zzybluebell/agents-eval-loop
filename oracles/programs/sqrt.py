"""sqrt(x, epsilon): a float within epsilon of the square root of x. Domain: x >= 1, epsilon > 0.

(P) the docstring's own contract: |result - sqrt(x)| <= epsilon. Any value in that interval
is correct, so the differential test accepts any such value too.
Bounds keep the reference's loop terminating in floating point (x <= 1e4, epsilon >= 1e-6).
"""

import math

from hypothesis import strategies as st

ARGS = st.tuples(st.floats(1.0, 1e4), st.floats(1e-6, 1.0))


def _valid(args, out):
    x, epsilon = args
    return isinstance(out, float) and abs(out - math.sqrt(x)) <= epsilon


def check(args, out):
    assert _valid(args, out), f"{out!r} is not within epsilon of sqrt(x)"


def same(got, want, args):
    return _valid(args, got)
