"""Freeze which original QuixBugs tests are visible to the agent and which stay hidden.

Rule (fixed before any mutant or agent run): per program, take the tests that passed on the
correct version in the E0 baseline, sort them, shuffle with random.Random(f"{SEED}:{program}"),
and make the first ceil(n/2) visible. Ordering within each half follows the test file.

    python -m harness.split results/quixbugs_baseline/<run_id>.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

SEED = 20261126
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPLIT_FILE = PROJECT_ROOT / "benchmarks" / "derived" / "quixbugs_split.json"


def node_id(test_id: str) -> str:
    """'python_testcases.test_gcd::test_gcd[x]' -> 'python_testcases/test_gcd.py::test_gcd[x]'."""
    module, _, name = test_id.partition("::")
    return module.replace(".", "/") + ".py::" + name


def runnable_tests(baseline_log: Path) -> dict[str, list[str]]:
    """Node ids, in file order, of tests that passed on the correct version."""
    tests: dict[str, list[str]] = {}
    for line in baseline_log.read_text().splitlines():
        record = json.loads(line)
        if record["kind"] == "test_case" and record["variant"] == "correct" and record["outcome"] == "passed":
            program = record["task_id"].removeprefix("quixbugs/")
            tests.setdefault(program, []).append(node_id(record["test_id"]))
    return tests


def split(tests: dict[str, list[str]]) -> dict[str, dict[str, list[str]]]:
    result = {}
    for program, ids in sorted(tests.items()):
        shuffled = sorted(ids)
        random.Random(f"{SEED}:{program}").shuffle(shuffled)
        visible = set(shuffled[: math.ceil(len(ids) / 2)])
        result[program] = {"visible": [i for i in ids if i in visible],
                           "hidden": [i for i in ids if i not in visible]}
    return result


def load() -> dict[str, dict[str, list[str]]]:
    return json.loads(SPLIT_FILE.read_text())["programs"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Freeze the visible/hidden test split.")
    parser.add_argument("baseline_log", type=Path)
    args = parser.parse_args(argv)
    if SPLIT_FILE.exists():
        parser.error(f"{SPLIT_FILE} exists; the split is frozen. Delete it deliberately to redo it.")
    programs = split(runnable_tests(args.baseline_log))
    SPLIT_FILE.parent.mkdir(parents=True, exist_ok=True)
    SPLIT_FILE.write_text(json.dumps({
        "rule": __doc__.split("\n\n")[1].strip(), "seed": SEED,
        "source": str(args.baseline_log.resolve().relative_to(PROJECT_ROOT)), "programs": programs,
    }, indent=1) + "\n")
    visible = sum(len(p["visible"]) for p in programs.values())
    total = visible + sum(len(p["hidden"]) for p in programs.values())
    print(f"{len(programs)} programs, {visible}/{total} tests visible -> {SPLIT_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
