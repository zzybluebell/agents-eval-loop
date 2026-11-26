"""rpn_eval(tokens): the value of an expression in Reverse Polish Notation (floats, + - * /).

Inputs are generated as valid expressions over 1.0-9.0 that never divide by zero.
(D) rewrite the RPN as a fully parenthesised infix expression and let Python evaluate it.
"""

from hypothesis import strategies as st

_NUMBER = st.integers(1, 9).map(float)


@st.composite
def _expression(draw, depth=3):
    if depth == 0 or draw(st.booleans()):
        return [draw(_NUMBER)]
    left, right = draw(_expression(depth - 1)), draw(_expression(depth - 1))
    ops = ["+", "-", "*"] + (["/"] if _value(right) != 0 else [])
    return left + right + [draw(st.sampled_from(ops))]


def _infix(tokens):
    stack = []
    for token in tokens:
        if isinstance(token, float):
            stack.append(repr(token))
        else:
            b, a = stack.pop(), stack.pop()
            stack.append(f"({a} {token} {b})")
    return stack.pop()


def _value(tokens):
    return eval(_infix(tokens), {"__builtins__": {}})  # generated numbers and operators only


ARGS = _expression().map(lambda tokens: (tokens,))


def check(args, out):
    (tokens,) = args
    assert out == _value(tokens), f"expected {_value(tokens)}"
