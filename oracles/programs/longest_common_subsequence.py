"""longest_common_subsequence(a, b): a longest string that is a subsequence of both a and b.

Any longest answer is fine (the docstring says so), so the differential test accepts any
valid answer of the reference's length. Strings are short because the reference is exponential.
(P) the answer is a subsequence of a and of b.
(D) its length equals the best found by trying every subsequence of the shorter string.
"""

from itertools import combinations

from hypothesis import strategies as st

_WORD = st.text(alphabet="abc", max_size=6)
ARGS = st.tuples(_WORD, _WORD)


def _is_subsequence(small, big):
    rest = iter(big)
    return all(ch in rest for ch in small)


def _best_length(a, b):
    short, other = sorted((a, b), key=len)
    return max((r for r in range(len(short) + 1) for c in combinations(short, r)
                if _is_subsequence("".join(c), other)), default=0)


def _valid(args, out):
    a, b = args
    return isinstance(out, str) and _is_subsequence(out, a) and _is_subsequence(out, b)


def check(args, out):
    assert _valid(args, out), "not a common subsequence"
    assert len(out) == _best_length(*args), f"a common subsequence of length {_best_length(*args)} exists"


def same(got, want, args):
    return _valid(args, got) and len(got) == len(want)
