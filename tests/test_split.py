import json
import math
from pathlib import Path

from harness import split

ROOT = Path(__file__).resolve().parent.parent


def test_node_id():
    assert split.node_id("python_testcases.test_gcd::test_gcd[input_data0-17]") == \
        "python_testcases/test_gcd.py::test_gcd[input_data0-17]"


def test_split_is_deterministic_half_and_keeps_file_order():
    tests = {"p": [f"t.py::test{i}" for i in range(7)]}
    first, second = split.split(tests), split.split(tests)
    assert first == second
    visible, hidden = first["p"]["visible"], first["p"]["hidden"]
    assert len(visible) == math.ceil(7 / 2) and sorted(visible + hidden) == sorted(tests["p"])
    assert visible == [t for t in tests["p"] if t in visible]


def test_frozen_split_matches_its_rule_and_source():
    frozen = json.loads(split.SPLIT_FILE.read_text())
    assert frozen["seed"] == split.SEED
    recomputed = split.split(split.runnable_tests(ROOT / frozen["source"]))
    assert recomputed == frozen["programs"]
