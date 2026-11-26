"""lcs_length(s, t): the length of the longest substring (contiguous) that s and t share.

(D) definition: try every substring of s and keep the longest that occurs in t.
A three-letter alphabet makes shared substrings common.
"""

from hypothesis import strategies as st

_WORD = st.text(alphabet="abc", max_size=12)
ARGS = st.tuples(_WORD, _WORD)


def _longest(s, t):
    return max((j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if s[i:j] in t), default=0)


def check(args, out):
    s, t = args
    assert out == _longest(s, t), f"expected {_longest(s, t)}"
