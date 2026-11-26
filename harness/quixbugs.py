"""QuixBugs (Python half): task list and the in-sandbox pytest command.

The benchmark checkout is mounted read-only; each run copies only the files the
Python tests need into a fresh tmpfs workspace, so nothing is ever written back.
"""

from __future__ import annotations

import json
from pathlib import Path

VARIANTS = ("buggy", "correct")
EXPECTED_PROGRAM_COUNT = 40
BENCH_MOUNT = "/bench"
WORKSPACE = "/work/qb"
OUT_MOUNT = "/out"
# Everything the Python tests import or read; the Java half and the PDF stay out.
_NEEDED = ("conftest.py", "python_programs", "correct_python_programs",
           "python_testcases", "json_testcases")


def programs(root: Path) -> list[str]:
    """Program names, one per python_testcases/test_<name>.py file."""
    names = sorted(p.stem.removeprefix("test_") for p in (root / "python_testcases").glob("test_*.py"))
    if len(names) != EXPECTED_PROGRAM_COUNT:
        raise ValueError(f"expected {EXPECTED_PROGRAM_COUNT} QuixBugs programs, found {len(names)}")
    return names


def sandbox_command(program: str, variant: str, timeout_s: float, junit_name: str) -> list[str]:
    """Shell-free argv: the copy-then-test script receives every value as a positional arg."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    pytest_args = [
        "-p", "no:cacheprovider", "-q", "--rootdir", WORKSPACE,
        f"--timeout={timeout_s:g}", f"--junitxml={OUT_MOUNT}/{junit_name}",
        f"python_testcases/test_{program}.py",
    ]
    if variant == "correct":
        pytest_args.append("--correct")
    sources = " ".join(f"{BENCH_MOUNT}/{name}" for name in _NEEDED)
    script = f'mkdir {WORKSPACE} && cp -r {sources} {WORKSPACE}/ && cd {WORKSPACE} && exec python -m pytest "$@"'
    return ["sh", "-c", script, "sh", *pytest_args]


def e1_programs(project_root: Path) -> tuple[list[str], dict[str, str]]:
    """Programs with an L2 oracle, minus those whose reference fails its own docstring
    (benchmarks/derived/reference_issues.json); returns (eligible, {excluded: reason})."""
    with_oracle = sorted(p.stem for p in (project_root / "oracles" / "programs").glob("*.py"))
    issues = json.loads((project_root / "benchmarks" / "derived" / "reference_issues.json").read_text())
    excluded = {p: v["issue"] for p, v in issues["programs"].items() if v["exclude_from_e1"]}
    return [p for p in with_oracle if p not in excluded], excluded
