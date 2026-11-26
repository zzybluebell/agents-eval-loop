"""topological_ordering(nodes): every node once, each before all the nodes it has edges to.

Inputs: random DAGs of 1-8 nodes (edges only from earlier to later in a hidden order), given
in shuffled order, with matching .incoming_nodes and .outgoing_nodes.
(P) the output holds every node exactly once and respects every edge. Several orders are
valid ("in an order that ..."), so the differential test accepts any valid order.
Nodes come back as copies, so both checks compare node values.
"""

from hypothesis import strategies as st

from graphs import Node, edge_list


@st.composite
def _dag(draw):
    n = draw(st.integers(1, 8))
    nodes = [Node(i) for i in range(n)]
    edges = edge_list(draw, n, lambda u, v: u < v, 12)
    for node in nodes:
        node.outgoing_nodes = [nodes[v] for u, v in edges if u == node.value]
        node.incoming_nodes = [nodes[u] for u, v in edges if v == node.value]
    return (draw(st.permutations(nodes)),)


ARGS = _dag()


def _valid(args, out):
    (nodes,) = args
    order = [getattr(node, "value", None) for node in out] if isinstance(out, list) else []
    if sorted(order, key=repr) != sorted((n.value for n in nodes), key=repr):
        return False
    position = {value: i for i, value in enumerate(order)}
    return all(position[n.value] < position[m.value] for n in nodes for m in n.outgoing_nodes)


def check(args, out):
    assert _valid(args, out), "not a topological ordering of every node"


def same(got, want, args):
    return _valid(args, got)
