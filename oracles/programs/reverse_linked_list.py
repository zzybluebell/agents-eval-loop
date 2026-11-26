"""reverse_linked_list(node): the head of the list reversed. Domain: acyclic, possibly empty (None).

(P) walking the result gives the input's values in reverse order. Nodes come back as copies
(each call gets its own copy of the input), so both checks compare values, not identities.
"""

from hypothesis import strategies as st

from graphs import Node, values


@st.composite
def _linked_list(draw):
    head = None
    for value in draw(st.lists(st.integers(0, 99), max_size=10)):
        head = Node(value, head)
    return (head,)


ARGS = _linked_list()


def check(args, out):
    expected = values(args[0])[::-1]
    assert values(out) == expected, f"expected values {expected}"


def same(got, want, args):
    return values(got) == values(want)
