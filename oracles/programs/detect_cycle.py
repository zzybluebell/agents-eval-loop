"""detect_cycle(node): whether the linked list starting at node is cyclic. Domain: a non-empty list.

(D) walk the list remembering every node seen; a repeat means a cycle.
Inputs: 1-12 nodes, half of them with the last node pointing back to a random earlier node.
"""

from hypothesis import strategies as st

from graphs import Node


@st.composite
def _linked_list(draw):
    nodes = [Node(i) for i in range(draw(st.integers(1, 12)))]
    for node, nxt in zip(nodes, nodes[1:]):
        node.successor = nxt
    if draw(st.booleans()):
        nodes[-1].successor = nodes[draw(st.integers(0, len(nodes) - 1))]
    return (nodes[0],)


ARGS = _linked_list()


def _cyclic(head):
    seen, node = set(), head
    while node is not None:
        if id(node) in seen:
            return True
        seen.add(id(node))
        node = node.successor
    return False


def check(args, out):
    assert out is _cyclic(args[0]), f"expected {_cyclic(args[0])}"
