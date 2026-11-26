"""shortest_paths(source, weight_by_edge): least path weight from source to every node in the graph.

Inputs: 1-6 nodes 'A'..'F', source 'A', weights from potentials (some negative, no negative
cycle). Every node that starts an edge is the source or also ends an edge: the reference
only tracks nodes that end an edge and raises KeyError otherwise.
(D) the expected dict covers the source and every edge target; values by n rounds of relaxation.
"""

from hypothesis import strategies as st

from graphs import edge_list, potentials_weights

NAMES = "ABCDEF"


@st.composite
def _args(draw):
    n = draw(st.integers(1, 6))
    edges = set(edge_list(draw, n, lambda u, v: u != v, 10))
    edges |= {(0, u) for u, _ in edges if u != 0 and u not in {v for _, v in edges}}
    weights = potentials_weights(draw, sorted(edges), n)
    return "A", {(NAMES[u], NAMES[v]): w for (u, v), w in weights.items()}


ARGS = _args()


def _expected(source, weights):
    best = {v: float("inf") for _, v in weights}
    best[source] = 0
    for _ in range(len(best)):
        for (u, v), w in weights.items():
            best[v] = min(best[v], best[u] + w)
    return best


def check(args, out):
    assert out == _expected(*args), f"expected {_expected(*args)}"
