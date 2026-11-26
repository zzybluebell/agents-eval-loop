"""is_valid_parenthesization(parens): whether a string of '(' and ')' is properly nested.

(D) definition by rewriting: keep deleting "()" pairs; the string is nested iff nothing is left.
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.text(alphabet="()", max_size=24))


def _nested(parens):
    while "()" in parens:
        parens = parens.replace("()", "")
    return parens == ""


def check(args, out):
    (parens,) = args
    assert out is _nested(parens), f"expected {_nested(parens)}"
