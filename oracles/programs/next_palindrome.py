"""next_palindrome(digit_list): the digits of the smallest palindrome greater than the input.

Domain: the input is a palindrome written as decimal digits, most significant first, no
leading zero (up to 7 digits, so the brute force below stays fast).
(D) count upwards from the input's value until a palindrome appears.
"""

from hypothesis import strategies as st


@st.composite
def _palindrome(draw):
    length = draw(st.integers(1, 7))
    first = draw(st.integers(0 if length == 1 else 1, 9))
    half = [first] + draw(st.lists(st.integers(0, 9), min_size=(length + 1) // 2 - 1,
                                   max_size=(length + 1) // 2 - 1))
    return (half + half[: length // 2][::-1],)


ARGS = _palindrome()


def _next(value):
    value += 1
    while str(value) != str(value)[::-1]:
        value += 1
    return [int(d) for d in str(value)]


def check(args, out):
    (digits,) = args
    expected = _next(int("".join(map(str, digits))))
    assert out == expected, f"expected {expected}"
