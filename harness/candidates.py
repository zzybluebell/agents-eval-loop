"""Host side of run_candidates: run many versions of one program through chosen checks.

A "run" is one check: l1 (all original tests), l1v (the visible original tests),
l2a / l2b (property / differential tests) with a Hypothesis seed and example count, or
l2, which runs l2a and l2b in one process and is reported as two results, "l2a@<seed>"
and "l2b@<seed>", split by test file. A candidate is "killed" when the check did not
pass: a failing test, a crash at import, or the wall clock (which, for l2, counts against
both files). pytest exit codes 3-5 are harness problems.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from harness import junit, quixbugs, sandbox

IMAGE = "ael-harness-py:2"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
_KILLED_EXITS = {1, 2}  # tests failed; interrupted (e.g. the candidate does not import)


def snapshot(dest: Path) -> str:
    """Freeze oracles/ and the in-container runner into dest; returns a hash of their content.

    Sandboxes mount the snapshot, so editing oracles during a long run cannot change it, and
    the run keeps the exact oracle code it used.
    """
    shutil.copytree(PROJECT_ROOT / "oracles", dest / "oracles", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(PROJECT_ROOT / "harness" / "incontainer", dest / "runner",
                    ignore=shutil.ignore_patterns("__pycache__"))
    digest = hashlib.sha256()
    for path in sorted(p for p in dest.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(dest)).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


@dataclass(frozen=True)
class RunResult:
    candidate_id: str
    run: str
    process: str  # the pytest process it came from; l2a@s and l2b@s share one
    exit_code: int | None
    seconds: float
    status: str  # killed | survived | tool_error
    first_failure: str


def run_program(program: str, candidates: list[tuple[str, str]], runs: list[dict], bench: Path,
                work_dir: Path, frozen: Path, visible: list[str] | None = None, timeout_s: float = 2.0,
                wall_s: float = 60.0) -> list[RunResult]:
    """`candidates` is [(id, source)]; `frozen` is a snapshot() directory.
    Returns one RunResult per (candidate, run)."""
    cands, out = work_dir / "cands", work_dir / "out"
    cands.mkdir(parents=True)
    out.mkdir()
    for candidate_id, source in candidates:
        (cands / f"{candidate_id}.py").write_text(source)
    job = {"program": program, "runs": runs, "visible": visible or [], "timeout_s": timeout_s,
           "wall_s": wall_s, "candidates": [{"id": c, "file": f"{c}.py"} for c, _ in candidates]}
    (cands / "job.json").write_text(json.dumps(job))
    box = sandbox.Sandbox(
        image=IMAGE, limits=sandbox.Limits(memory="1280m", pids=512,
                                           wall_seconds=60 + wall_s * len(candidates) * len(runs)),
        mounts=(sandbox.Mount(bench, quixbugs.BENCH_MOUNT),
                sandbox.Mount(frozen / "oracles", "/oracles"),
                sandbox.Mount(frozen / "runner", "/runner"),
                sandbox.Mount(cands, "/cands"),
                sandbox.Mount(out, "/out", read_only=False)),
    )
    result = sandbox.run(box, ["python", "/runner/run_candidates.py", "/cands/job.json"])
    runs_log = out / "runs.jsonl"
    if result.exit_code != 0 or not runs_log.exists():
        raise RuntimeError(f"{program}: runner failed (exit {result.exit_code}): {result.stderr[-1500:]}")
    suites = {run["name"]: run["suite"] for run in runs}
    results = []
    for line in runs_log.read_text().splitlines():
        record = json.loads(line)
        xml = out / f"{record['id']}.{record['run']}.xml"
        if suites[record["run"]] == "l2":
            seed = record["run"].partition("@")[2]
            results += [_result(record, f"{part}@{seed}", xml, f"test_{part}_") for part in ("l2a", "l2b")]
        else:
            results.append(_result(record, record["run"], xml, ""))
    return results


def _result(record: dict, name: str, xml: Path, file_mark: str) -> RunResult:
    """Status of one check; `file_mark` picks that check's test file out of a shared run."""
    code = record["exit"]
    failure = _first_failure(xml, file_mark)
    if code is not None and code not in (0, *_KILLED_EXITS):
        status = "tool_error"
    elif code is None:
        status = "killed"  # wall clock: cannot tell which file hung, so both count
    elif file_mark and xml.exists():
        status = "killed" if failure or not _has_cases(xml, file_mark) else "survived"
    else:
        status = "survived" if code == 0 else "killed"
    return RunResult(record["id"], name, record["run"], code, record["seconds"], status,
                     failure or ("" if status == "survived" else record["tail"][-300:]))


def _has_cases(xml: Path, file_mark: str) -> bool:
    return any(file_mark in case.test_id for case in junit.parse(xml))


def _first_failure(xml: Path, file_mark: str) -> str:
    if not xml.exists():
        return ""
    for case in junit.parse(xml):
        if file_mark in case.test_id and case.outcome in ("failed", "error", "timeout"):
            return f"{case.test_id}: {case.message}"
    return ""
