"""to_base(num, b): num written in base b, digits 0-9 then A-Z. Domain: num > 0, 2 <= b <= 36.

(P) non-empty, only digits valid in base b, no leading zero, and reading it back in base b gives num.
"""

import string

from hypothesis import strategies as st

ALPHABET = string.digits + string.ascii_uppercase
ARGS = st.tuples(st.integers(1, 10**15), st.integers(2, 36))


def check(args, out):
    num, b = args
    assert isinstance(out, str) and out, "not a non-empty string"
    assert set(out) <= set(ALPHABET[:b]), "uses a digit outside the base"
    assert out[0] != "0", "leading zero"
    assert int(out, b) == num, "does not read back as num"
