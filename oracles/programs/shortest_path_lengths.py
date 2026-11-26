"""shortest_path_lengths(n, length_by_edge): shortest path length for every ordered pair of node ids.

Inputs: 1-6 nodes, edges without self-loops (the reference keeps a self-loop's length instead
of 0 for (i, i)), weights built from potentials so some are negative but no cycle is.
(D) for each source, the minimum over walks by n rounds of relaxation; inf when unreachable.
"""

from hypothesis import strategies as st

from graphs import edge_list, potentials_weights


@st.composite
def _args(draw):
    n = draw(st.integers(1, 6))
    edges = edge_list(draw, n, lambda u, v: u != v, 12)
    return n, potentials_weights(draw, edges, n)


ARGS = _args()


def _expected(n, lengths):
    table = {}
    for source in range(n):
        best = {source: 0}
        for _ in range(n):
            for (u, v), w in lengths.items():
                if u in best and best[u] + w < best.get(v, float("inf")):
                    best[v] = best[u] + w
        table.update({(source, t): best.get(t, float("inf")) for t in range(n)})
    return table


def check(args, out):
    expected = _expected(*args)
    wrong = [pair for pair, value in expected.items() if out[pair] != value]
    assert not wrong, f"wrong length for {wrong[:3]}"
