"""breadth_first_search(startnode, goalnode): whether goalnode is reachable from startnode.

Inputs: random digraphs of 1-8 nodes (cycles and self-loops allowed); start may equal goal.
(D) reachability by an explicit walk over .successors with a visited set.
"""

from hypothesis import strategies as st

from graphs import digraph


@st.composite
def _args(draw):
    nodes, _ = draw(digraph())
    return nodes[draw(st.integers(0, len(nodes) - 1))], nodes[draw(st.integers(0, len(nodes) - 1))]


ARGS = _args()


def _reachable(start, goal):
    seen, stack = set(), [start]
    while stack:
        node = stack.pop()
        if node is goal:
            return True
        if id(node) not in seen:
            seen.add(id(node))
            stack.extend(node.successors)
    return False


def check(args, out):
    assert out is _reachable(*args), f"expected {_reachable(*args)}"
