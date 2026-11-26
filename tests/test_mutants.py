from pathlib import Path

from harness import mutants

SOURCE = "def f(a, b):\n    if a < b:\n        return a + 1\n    return b\n"


def test_generate_gives_distinct_real_mutants_with_stable_ids(tmp_path: Path):
    source = tmp_path / "f.py"
    source.write_text(SOURCE)
    first = mutants.generate("f", source)
    assert first and len({m.source for m in first}) == len(first)
    assert all(m.source != SOURCE for m in first)
    assert [m.mutant_id for m in first] == [f"f-m{i:03d}" for i in range(len(first))]
    assert [m.source for m in mutants.generate("f", source)] == [m.source for m in first]
    assert source.read_text() == SOURCE  # the original file is never touched
    assert any("-    if a < b:" in m.diff for m in first)
