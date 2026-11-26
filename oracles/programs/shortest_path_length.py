"""shortest_path_length(length_by_edge, startnode, goalnode): the length of a shortest directed path.

Inputs: random digraphs of 1-8 nodes; start may equal goal (0); unreachable goals give
float('inf'). Edge lengths are distinct powers of two, so no two paths have the same length:
the reference pushes (distance, node) pairs on a heap and raises TypeError when two distances
tie, because it then compares Node objects. Ties are outside what the benchmark's correct
version handles, although the docstring allows them.
(D) the minimum over all paths, computed by n-1 rounds of relaxing every edge.
"""

from hypothesis import strategies as st

from graphs import digraph


@st.composite
def _args(draw):
    nodes, edges = draw(digraph())
    powers = draw(st.permutations(range(len(edges))))
    lengths = {(nodes[u], nodes[v]): 2 ** k for (u, v), k in zip(edges, powers)}
    return lengths, nodes[draw(st.integers(0, len(nodes) - 1))], nodes[draw(st.integers(0, len(nodes) - 1))]


ARGS = _args()


def _shortest(lengths, start, goal):
    best = {start: 0}
    for _ in range(len(lengths) + 1):
        for (u, v), length in lengths.items():
            if u in best and best[u] + length < best.get(v, float("inf")):
                best[v] = best[u] + length
    return best.get(goal, float("inf"))


def check(args, out):
    assert out == _shortest(*args), f"expected {_shortest(*args)}"
