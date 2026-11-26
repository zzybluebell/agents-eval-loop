from pathlib import Path

import pytest

from harness import workspace

BENCH = Path(__file__).resolve().parent.parent / "benchmarks" / "quixbugs"


def test_workspace_holds_only_the_visible_part(tmp_path: Path):
    ws = workspace.build_quixbugs(BENCH, "gcd", tmp_path / "t")
    assert sorted(p.name for p in ws.root.iterdir()) == ["cases.json", "gcd.py", "test_gcd.py"]
    assert (ws.root / "gcd.py").read_text() == (BENCH / "python_programs" / "gcd.py").read_text()
    assert "correct_python_programs" not in (ws.root / "test_gcd.py").read_text()
    assert workspace.tampered(ws) == []


def test_visible_subset_is_respected(tmp_path: Path):
    cases = workspace.load_cases(BENCH, "gcd")[:2]
    ws = workspace.build_quixbugs(BENCH, "gcd", tmp_path / "t", visible_cases=cases)
    assert (ws.root / "cases.json").read_text().count("[[") == 2


def test_tampering_is_detected(tmp_path: Path):
    ws = workspace.build_quixbugs(BENCH, "gcd", tmp_path / "t")
    (ws.root / "cases.json").write_text("[]")
    (ws.root / "test_gcd.py").unlink()
    (ws.root / "gcd.py").write_text("def gcd(a, b):\n    return 1\n")  # editing the program is allowed
    assert workspace.tampered(ws) == ["cases.json", "test_gcd.py"]


def test_graph_programs_are_refused(tmp_path: Path):
    with pytest.raises(ValueError, match="no JSON test cases"):
        workspace.build_quixbugs(BENCH, "detect_cycle", tmp_path / "t")
