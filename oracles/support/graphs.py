"""Hypothesis helpers for the QuixBugs programs that take graph or linked-list nodes.

Nodes subclass the benchmark's own Node (python_testcases/node.py) only to get a readable
repr in counterexamples; the programs see the same attributes. Every list attribute is
assigned a fresh list, never appended to: Node's defaults are shared mutable lists.
Copied into the sandbox next to the generated tests; it never runs on the host.
"""

from hypothesis import strategies as st

from python_testcases.node import Node as _BenchNode


class Node(_BenchNode):
    def __repr__(self):
        nxt = getattr(self.successor, "value", None)
        succ = [getattr(n, "value", n) for n in self.successors]
        return f"Node({self.value!r}, successor={nxt!r}, successors={succ!r})"


def values(head, limit=1000):
    """Values along .successor from head (stops after `limit` nodes, so a cycle cannot hang)."""
    out = []
    while head is not None and len(out) < limit:
        out.append(head.value)
        head = head.successor
    return out


@st.composite
def digraph(draw, max_nodes=8, max_out=4):
    """(nodes, edges): nodes with .successors set; edges as (i, j) index pairs, no duplicates."""
    n = draw(st.integers(1, max_nodes))
    nodes = [Node(i) for i in range(n)]
    edges = []
    for i, node in enumerate(nodes):
        targets = draw(st.lists(st.integers(0, n - 1), unique=True, max_size=min(max_out, n)))
        node.successors = [nodes[j] for j in targets]
        edges += [(i, j) for j in targets]
    return nodes, edges


def potentials_weights(draw, edges, n, low=0, high=20):
    """Edge weights c(u,v) + p(u) - p(v) with c >= 0: some negative, never a negative cycle."""
    potential = draw(st.lists(st.integers(-10, 10), min_size=n, max_size=n))
    return {(u, v): draw(st.integers(low, high)) + potential[u] - potential[v] for u, v in edges}


def edge_list(draw, n, allowed, max_size):
    """Distinct (u, v) pairs over range(n) with allowed(u, v); [] when none can exist (n == 1)."""
    candidates = [(u, v) for u in range(n) for v in range(n) if allowed(u, v)]
    if not candidates:
        return []
    return draw(st.lists(st.sampled_from(candidates), unique=True, max_size=max_size))
