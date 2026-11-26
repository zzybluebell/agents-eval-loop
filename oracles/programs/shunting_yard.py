"""shunting_yard(tokens): infix tokens (ints, + - * /, no parentheses) reordered into RPN.

(P) the RPN uses exactly the input's tokens, keeps the numbers in their original order, and
evaluates (exactly, with fractions) to the same value as the infix expression under the usual
precedence. "Equivalent RPN" allows several orders; the differential test still compares
with the reference's exact output, as the original tests do. Numbers are 1-9 (no division by 0).
"""

from collections import Counter
from fractions import Fraction

from hypothesis import strategies as st


@st.composite
def _infix(draw):
    numbers = draw(st.lists(st.integers(1, 9), max_size=6))
    tokens = []
    for i, number in enumerate(numbers):
        if i:
            tokens.append(draw(st.sampled_from("+-*/")))
        tokens.append(number)
    return (tokens,)


ARGS = _infix()


def _eval_rpn(tokens):
    stack = []
    for token in tokens:
        if isinstance(token, int):
            stack.append(Fraction(token))
        else:
            b, a = stack.pop(), stack.pop()
            stack.append({"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else None}[token])
    assert len(stack) == 1, "not a single well-formed expression"
    return stack[0]


def check(args, out):
    (tokens,) = args
    assert isinstance(out, list) and Counter(map(str, out)) == Counter(map(str, tokens)), "different tokens"
    assert [t for t in out if isinstance(t, int)] == [t for t in tokens if isinstance(t, int)], "numbers reordered"
    if tokens:
        infix = " ".join(f"Fraction({t})" if isinstance(t, int) else t for t in tokens)
        assert _eval_rpn(out) == eval(infix, {"Fraction": Fraction, "__builtins__": {}}), "different value"
