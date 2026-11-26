"""E0 baseline: every QuixBugs Python test against the buggy and the correct version.

    python -m harness.baseline [--timeout 10] [--programs gcd,quicksort]

One sandbox per (program, variant). Writes results/quixbugs_baseline/<run_id>.jsonl
(one line per test case) and <run_id>.summary.csv (one row per program and variant).
"""

from __future__ import annotations

import argparse
import csv
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from harness import integrity, junit, quixbugs, sandbox
from harness.runlog import RunLog, new_run_id, versions

IMAGE = "ael-harness-py:1"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS = PROJECT_ROOT / "results" / "quixbugs_baseline"


def run_one(pin: integrity.Pin, program: str, variant: str, timeout_s: float,
            raw_dir: Path, limits: sandbox.Limits) -> tuple[sandbox.SandboxResult, list[junit.CaseResult]]:
    junit_name = f"{program}.{variant}.xml"
    box = sandbox.Sandbox(
        image=IMAGE, limits=limits,
        mounts=(sandbox.Mount(pin.path, quixbugs.BENCH_MOUNT),
                sandbox.Mount(raw_dir, quixbugs.OUT_MOUNT, read_only=False)),
    )
    result = sandbox.run(box, quixbugs.sandbox_command(program, variant, timeout_s, junit_name))
    junit_path = raw_dir / junit_name
    return result, (junit.parse(junit_path) if junit_path.exists() else [])


def expectation(variant: str, counts: Counter, ran: bool) -> str:
    """Correct versions should pass everything that runs; buggy ones should fail something."""
    if not ran:
        return "sandbox_error"
    bad = counts["failed"] + counts["error"] + counts["timeout"]
    if variant == "correct":
        return "ok" if bad == 0 else "correct_version_fails"
    return "ok" if bad > 0 else "bug_not_detected"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--timeout", type=float, default=10.0, help="per test case, seconds")
    parser.add_argument("--wall", type=float, default=300.0, help="per sandbox, seconds")
    parser.add_argument("--programs", help="comma-separated subset (default: all 40)")
    args = parser.parse_args(argv)

    pin = integrity.load_pin(PROJECT_ROOT, "quixbugs")
    integrity.check(pin)
    names = quixbugs.programs(pin.path)
    if args.programs:
        wanted = args.programs.split(",")
        unknown = sorted(set(wanted) - set(names))
        if unknown:
            parser.error(f"unknown programs: {unknown}")
        names = [n for n in names if n in wanted]

    run_id = new_run_id()
    raw_dir = RESULTS / "raw" / run_id
    raw_dir.mkdir(parents=True)
    limits = sandbox.Limits(wall_seconds=args.wall)
    log = RunLog(RESULTS / f"{run_id}.jsonl", run_id)
    log.write("run_start", experiment="E0-quixbugs-baseline",
              benchmark={"name": pin.name, "url": pin.url, "commit": pin.commit},
              params={"timeout_s": args.timeout, "limits": asdict(limits), "image": IMAGE,
                      "runslow": False, "programs": names},
              versions=versions(PROJECT_ROOT, [IMAGE]))

    started, rows = time.monotonic(), []
    for program in names:
        for variant in quixbugs.VARIANTS:
            result, cases = run_one(pin, program, variant, args.timeout, raw_dir, limits)
            for case in cases:
                log.write("test_case", task_id=f"quixbugs/{program}", variant=variant, **asdict(case))
            counts = Counter(case.outcome for case in cases)
            row = {"program": program, "variant": variant, "total": len(cases),
                   **{o: counts[o] for o in junit.OUTCOMES},
                   "pytest_exit": result.exit_code, "sandbox_seconds": round(result.wall_seconds, 2),
                   "expectation": expectation(variant, counts, bool(cases))}
            if not cases:
                log.write("sandbox_error", task_id=f"quixbugs/{program}", variant=variant,
                          exit_code=result.exit_code, stderr=result.stderr[-2000:], stdout=result.stdout[-2000:])
            log.write("task_summary", **row)
            rows.append(row)
            print(f"{program:28} {variant:8} " + " ".join(f"{o}={row[o]}" for o in junit.OUTCOMES)
                  + f"  [{row['expectation']}]", flush=True)

    _write_csv(RESULTS / f"{run_id}.summary.csv", rows)
    anomalies = [r for r in rows if r["expectation"] != "ok"]
    log.write("run_end", seconds=round(time.monotonic() - started, 1), tasks=len(rows),
              anomalies=[{k: r[k] for k in ("program", "variant", "expectation")} for r in anomalies])
    log.close()
    print(f"\nrun {run_id}: {len(rows)} sandboxes, {len(anomalies)} not as expected -> {log.path}")
    return 0


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    raise SystemExit(main())
