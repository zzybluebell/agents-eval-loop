"""Run `dafny verify` and `dafny audit` in the pinned Dafny sandbox and classify the result.

A failed verification means "could not be proved", never "proved wrong": the status
names keep that distinction so the gate can send it to escalate rather than reject.

    python -m verifier.dafny verifier/examples/*.dfy
"""

from __future__ import annotations

import argparse
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from harness import sandbox
from harness.runlog import RunLog, new_run_id, versions

IMAGE = "ael-dafny:4.11.0"
PLATFORM = "linux/amd64"
SRC_MOUNT = "/src"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS = PROJECT_ROOT / "results" / "dafny_smoke"

_SUMMARY = re.compile(r"finished with (\d+) verified, (\d+) errors?(?:, (\d+) time outs?)?")
_AUDIT = re.compile(r"Dafny auditor completed with (\d+) findings?")


@dataclass(frozen=True)
class VerifyResult:
    # verified | not_proved | timeout | warnings | tool_error
    status: str
    verified: int
    errors: int
    timeouts: int
    exit_code: int | None
    seconds: float
    output: str


@dataclass(frozen=True)
class AuditResult:
    findings: int | None  # None when the auditor did not complete
    warnings: tuple[str, ...]
    exit_code: int | None


def _box(src_dir: Path, wall_seconds: float) -> sandbox.Sandbox:
    return sandbox.Sandbox(image=IMAGE, platform=PLATFORM,
                           mounts=(sandbox.Mount(src_dir, SRC_MOUNT),),
                           limits=sandbox.Limits(memory="2g", wall_seconds=wall_seconds))


def verify(path: Path, time_limit_s: int = 60, wall_seconds: float = 600.0) -> VerifyResult:
    cmd = ["dafny", "verify", "--cores", "1", "--verification-time-limit", str(time_limit_s),
           f"{SRC_MOUNT}/{path.name}"]
    result = sandbox.run(_box(path.parent, wall_seconds), cmd)
    out = result.stdout + result.stderr
    match = _SUMMARY.search(out)
    verified, errors, timeouts = (int(g or 0) for g in match.groups()) if match else (0, 0, 0)
    return VerifyResult(_status(result.exit_code, match is not None, errors, timeouts),
                        verified, errors, timeouts, result.exit_code, round(result.wall_seconds, 2), out[-4000:])


def _status(exit_code: int | None, summarised: bool, errors: int, timeouts: int) -> str:
    if exit_code is None:
        return "timeout"  # the whole sandbox ran out of wall time
    if summarised and timeouts:
        return "timeout"
    if summarised and errors:
        return "not_proved"
    if exit_code == 0:
        return "verified"
    # Dafny exits non-zero when warnings are present and --allow-warnings is off,
    # even with "0 errors"; such a file did not cleanly verify.
    return "warnings" if summarised else "tool_error"


def audit(path: Path, wall_seconds: float = 300.0) -> AuditResult:
    result = sandbox.run(_box(path.parent, wall_seconds), ["dafny", "audit", f"{SRC_MOUNT}/{path.name}"])
    out = result.stdout + result.stderr
    match = _AUDIT.search(out)
    warnings = tuple(line.strip() for line in out.splitlines() if ": Warning: " in line)
    return AuditResult(int(match.group(1)) if match else None, warnings, result.exit_code)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify and audit Dafny files in the sandbox.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--time-limit", type=int, default=60, help="per verification attempt, seconds")
    args = parser.parse_args(argv)

    run_id = new_run_id()
    log = RunLog(RESULTS / f"{run_id}.jsonl", run_id)
    log.write("run_start", experiment="E0-dafny-smoke",
              params={"image": IMAGE, "platform": PLATFORM, "time_limit_s": args.time_limit,
                      "files": [str(f) for f in args.files]},
              versions=versions(PROJECT_ROOT, [IMAGE]))
    started = time.monotonic()
    for path in args.files:
        v, a = verify(path, args.time_limit), audit(path)
        log.write("dafny_file", file=str(path), verify=asdict(v), audit=asdict(a))
        print(f"{path.name:24} verify={v.status:10} exit={v.exit_code} "
              f"audit_findings={a.findings} ({v.seconds}s)", flush=True)
    log.write("run_end", seconds=round(time.monotonic() - started, 1), files=len(args.files))
    log.close()
    print(f"\nrun {run_id} -> {log.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
