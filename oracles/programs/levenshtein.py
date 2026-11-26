"""levenshtein(source, target): the fewest single-character inserts, deletes or substitutions.

Strings are short (<= 5 of 'abc') because the reference implementation is exponential.
(P) |len(s) - len(t)| <= d <= max(len(s), len(t)), and d == 0 exactly when the strings match.
(D) the standard recursive definition of the distance, memoised. This re-derives the textbook
definition, so for this program L2a is close to a differential test.
"""

from functools import lru_cache

from hypothesis import strategies as st

_WORD = st.text(alphabet="abc", max_size=5)
ARGS = st.tuples(_WORD, _WORD)


@lru_cache(maxsize=None)
def _distance(s, t):
    if not s or not t:
        return len(s) + len(t)
    if s[0] == t[0]:
        return _distance(s[1:], t[1:])
    return 1 + min(_distance(s, t[1:]), _distance(s[1:], t), _distance(s[1:], t[1:]))


def check(args, out):
    s, t = args
    assert abs(len(s) - len(t)) <= out <= max(len(s), len(t)), "outside the trivial bounds"
    assert (out == 0) == (s == t), "zero distance must mean equal strings"
    assert out == _distance(s, t), f"expected {_distance(s, t)}"
