"""minimum_spanning_tree(weight_by_edge): edges that connect every vertex with the least total weight.

Inputs: connected undirected graphs on 1-6 vertices (a random spanning tree plus extra edges),
each edge given once as (u, v); weights 1-20, so ties and several optimal trees occur.
(D) brute force: the least weight over every |V|-1-edge subset that connects all vertices.
Any optimal tree is correct ("A set of edges ... has the least possible total weight"), so
the differential test accepts any valid optimal tree, not only the reference's.
"""

from itertools import combinations

from hypothesis import strategies as st

from graphs import edge_list


@st.composite
def _graph(draw):
    n = draw(st.integers(1, 6))
    pairs = {(draw(st.integers(1, v - 1)), v) for v in range(2, n + 1)}  # a spanning tree
    pairs |= {(u + 1, v + 1) for u, v in edge_list(draw, n, lambda u, v: u < v, 5)}
    return ({pair: draw(st.integers(1, 20)) for pair in sorted(pairs)},)


ARGS = _graph()


def _vertices(weights):
    return {v for edge in weights for v in edge}


def _spans(edges, vertices):
    group = {v: {v} for v in vertices}
    for u, v in edges:
        merged = group[u] | group[v]
        for w in merged:
            group[w] = merged
    return len(vertices) <= 1 or len(next(iter(group.values()))) == len(vertices)


def _best(weights):
    vertices = _vertices(weights)
    trees = [sum(weights[e] for e in c) for c in combinations(weights, max(len(vertices) - 1, 0))
             if _spans(c, vertices)]
    return min(trees, default=0)


def _valid(weights, out):
    vertices = _vertices(weights)
    return (isinstance(out, set) and out <= set(weights) and len(out) == max(len(vertices) - 1, 0)
            and _spans(out, vertices) and sum(weights[e] for e in out) == _best(weights))


def check(args, out):
    assert _valid(args[0], out), f"not a minimum spanning tree (best weight {_best(args[0])})"


def same(got, want, args):
    return _valid(args[0], got)
