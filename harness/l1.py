"""L1: run a task directory's example tests in the Python sandbox.

The task directory is mounted read-only and copied into a fresh tmpfs workspace, so
whatever the candidate code does at import or test time cannot touch the original.
"""

from __future__ import annotations

from pathlib import Path

from harness import junit, sandbox

IMAGE = "ael-harness-py:1"
TASK_MOUNT = "/task"
OUT_MOUNT = "/out"
_WORK = "/work/t"


def run_tests(task_dir: Path, test_file: str, out_dir: Path, timeout_s: float = 10.0,
              wall_seconds: float = 300.0) -> tuple[sandbox.SandboxResult, list[junit.CaseResult]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    junit_name = f"{Path(test_file).stem}.l1.xml"
    box = sandbox.Sandbox(
        image=IMAGE, limits=sandbox.Limits(wall_seconds=wall_seconds),
        mounts=(sandbox.Mount(task_dir, TASK_MOUNT), sandbox.Mount(out_dir, OUT_MOUNT, read_only=False)),
    )
    script = f'mkdir {_WORK} && cp -r {TASK_MOUNT}/. {_WORK}/ && cd {_WORK} && exec python -m pytest "$@"'
    command = ["sh", "-c", script, "sh", "-p", "no:cacheprovider", "-q", "--rootdir", _WORK,
               f"--timeout={timeout_s:g}", f"--junitxml={OUT_MOUNT}/{junit_name}", test_file]
    result = sandbox.run(box, command)
    junit_path = out_dir / junit_name
    return result, (junit.parse(junit_path) if junit_path.exists() else [])
