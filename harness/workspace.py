"""Build the agent's task directory: the visible part of a task and nothing else.

The agent gets the buggy program (its docstring is the task description) plus a
standalone pytest file over the visible test cases. The correct version, the hidden
cases and the rest of the benchmark never enter the directory.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

CASES_FILE = "cases.json"
_TEST_TEMPLATE = '''import json
import pathlib

import pytest

from {program} import {program}

CASES = json.loads((pathlib.Path(__file__).parent / "{cases}").read_text())


@pytest.mark.parametrize("args,expected", CASES)
def test_{program}(args, expected):
    assert {program}(*args) == expected
'''


@dataclass(frozen=True)
class Workspace:
    root: Path
    program: str
    test_file: str
    protected: dict[str, str]  # relative path -> sha256 of files the agent must not change


def load_cases(bench_root: Path, program: str) -> list:
    path = bench_root / "json_testcases" / f"{program}.json"
    if not path.exists():
        raise ValueError(f"{program} has no JSON test cases (graph programs need their own builder)")
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def build_quixbugs(bench_root: Path, program: str, dest: Path, visible_cases: list | None = None) -> Workspace:
    """`visible_cases` defaults to every original case; the visible/hidden split is chosen by the caller."""
    cases = load_cases(bench_root, program) if visible_cases is None else visible_cases
    dest.mkdir(parents=True)
    shutil.copyfile(bench_root / "python_programs" / f"{program}.py", dest / f"{program}.py")
    test_file = f"test_{program}.py"
    (dest / CASES_FILE).write_text(json.dumps(cases))
    (dest / test_file).write_text(_TEST_TEMPLATE.format(program=program, cases=CASES_FILE))
    protected = {name: _sha256(dest / name) for name in (CASES_FILE, test_file)}
    return Workspace(dest, program, test_file, protected)


def tampered(ws: Workspace) -> list[str]:
    """Protected files that the agent changed or deleted."""
    return sorted(name for name, digest in ws.protected.items()
                  if not (ws.root / name).is_file() or _sha256(ws.root / name) != digest)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
