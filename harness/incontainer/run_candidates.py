"""Runs INSIDE the harness sandbox (stdlib only): test many versions of one QuixBugs program.

    python /runner/run_candidates.py /cands/job.json

Mounts: /bench QuixBugs (ro), /oracles the project's oracles/ (ro), /cands candidate files
and job.json (ro), /out results (rw). Each candidate replaces python_programs/<p>.py in a
tmpfs copy of the benchmark; each (candidate, run) is its own pytest process with a memory
cap and a wall-clock limit. Writes /out/<id>.<run>.xml and one JSON line per run to
/out/runs.jsonl.
"""

import json
import os
import resource
import shutil
import string
import subprocess
import sys
import time
from pathlib import Path

QB = Path("/work/qb")
NEEDED = ("conftest.py", "python_programs", "correct_python_programs", "python_testcases", "json_testcases")
MEMORY_BYTES = 1 << 30


def prepare(program):
    QB.mkdir(parents=True)
    for name in NEEDED:
        source = Path("/bench") / name
        (shutil.copytree if source.is_dir() else shutil.copy)(source, QB / name)
    tests = QB / "ael_tests"
    tests.mkdir()
    for helper in Path("/oracles/support").glob("*.py"):
        shutil.copy(helper, tests)
    oracle = Path(f"/oracles/programs/{program}.py")
    if oracle.exists():
        shutil.copy(oracle, tests / f"oracle_{program}.py")
        for suite in ("l2a", "l2b"):
            template = string.Template(Path(f"/oracles/support/test_{suite}.py.tmpl").read_text())
            (tests / f"test_{suite}_{program}.py").write_text(template.substitute(p=program))


def suite_args(job, run):
    """l1 / l1v stop at the first failure (-x): a kill needs one failing test, not all of them.
    l2 runs both L2 files in one process; the host splits the outcome per file."""
    program, suite = job["program"], run["suite"]
    if suite == "l1":
        return ["-x", f"python_testcases/test_{program}.py", f"--timeout={job['timeout_s']}"]
    if suite == "l1v":
        return ["-x", *job["visible"], f"--timeout={job['timeout_s']}"]
    if suite in ("l2", "l2a", "l2b"):
        files = ["l2a", "l2b"] if suite == "l2" else [suite]
        return [*(f"ael_tests/test_{f}_{program}.py" for f in files), f"--hypothesis-seed={run['seed']}"]
    raise ValueError(f"unknown suite {suite!r}")


def limit_memory():
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))


def run_one(job, run, candidate_id):
    xml = f"/out/{candidate_id}.{run['name']}.xml"
    cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "--rootdir", str(QB),
           f"--junitxml={xml}", *suite_args(job, run)]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
           "AEL_MAX_EXAMPLES": str(run.get("max_examples", 200)),
           "AEL_SHRINK": "1" if run.get("shrink") else "0"}
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=QB, env=env, capture_output=True, text=True,
                              timeout=job["wall_s"], preexec_fn=limit_memory)
        code, tail = proc.returncode, (proc.stdout + proc.stderr)[-1500:]
    except subprocess.TimeoutExpired:
        code, tail = None, "wall timeout"
    return {"id": candidate_id, "run": run["name"], "exit": code,
            "seconds": round(time.monotonic() - started, 2), "tail": "" if code == 0 else tail}


def main():
    job = json.loads(Path(sys.argv[1]).read_text())
    prepare(job["program"])
    target = QB / "python_programs" / f"{job['program']}.py"
    with open("/out/runs.jsonl", "a") as log:
        for candidate in job["candidates"]:
            shutil.copyfile(Path("/cands") / candidate["file"], target)
            for run in job["runs"]:
                log.write(json.dumps(run_one(job, run, candidate["id"])) + "\n")
                log.flush()


if __name__ == "__main__":
    main()
