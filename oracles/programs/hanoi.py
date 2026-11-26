"""hanoi(height, start, end): the shortest list of moves (a, b) taking the stack from start to end.

Domain: height >= 0; start, end distinct pegs in 1..3 (the stack must move to a different peg).
(P) replay the moves under the puzzle's rules: always move a top disk, never onto a smaller
disk, finish with every disk on `end`, in exactly 2**height - 1 moves (the known minimum).
"""

from hypothesis import strategies as st

ARGS = st.tuples(st.integers(0, 8), st.sampled_from([1, 2, 3]), st.sampled_from([1, 2, 3])).filter(
    lambda args: args[1] != args[2])


def check(args, out):
    height, start, end = args
    pegs = {1: [], 2: [], 3: []}
    pegs[start] = list(range(height, 0, -1))  # bottom to top: largest first
    assert isinstance(out, list), "not a list"
    for step in out:
        a, b = step
        assert a in pegs and b in pegs and a != b, f"bad move {step!r}"
        assert pegs[a], f"move {step!r} from an empty peg"
        assert not pegs[b] or pegs[b][-1] > pegs[a][-1], f"move {step!r} puts a disk on a smaller one"
        pegs[b].append(pegs[a].pop())
    assert pegs[end] == list(range(height, 0, -1)), "stack not on the end peg"
    assert len(out) == 2**height - 1, f"{len(out)} moves, the minimum is {2**height - 1}"
