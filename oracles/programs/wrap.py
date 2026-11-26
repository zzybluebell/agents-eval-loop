"""wrap(text, cols): lines of at most cols characters whose concatenation is the text.

Domain used: single spaces between words, every word shorter than cols. The reference loops
forever when a line would start with a space followed by a word longer than cols - 1, so wider
inputs are outside what the benchmark's own correct version handles.
(P) the lines join back to the text, none is longer than cols, and no word is split (with words
shorter than cols, splitting one is never necessary).
"""

from hypothesis import strategies as st

_LETTERS = "abcdefghij"


@st.composite
def _text(draw):
    cols = draw(st.integers(2, 20))
    words = draw(st.lists(st.text(alphabet=_LETTERS, min_size=1, max_size=cols - 1), max_size=15))
    return " ".join(words), cols


ARGS = _text()


def check(args, out):
    text, cols = args
    assert isinstance(out, list) and out, "no lines"
    assert "".join(out) == text, "lines do not join back to the text"
    assert all(len(line) <= cols for line in out), "a line is longer than cols"
    position = 0
    for line in out[:-1]:
        position += len(line)
        if 0 < position < len(text):
            assert text[position - 1] == " " or text[position] == " ", f"word split at {position}"
