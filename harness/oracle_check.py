"""Gate for oracles: run the correct and the QuixBugs-buggy version of each program through
L1 and L2 with extra seeds and examples. A correct version that fails any check means the
oracle rejects correct code (or its generator leaves the documented domain): fix it before
E1. The buggy versions show which checks catch each A1 bug.

    python -m harness.oracle_check [--programs gcd,lis] [--seeds 11,12,13] [--examples 2000]
"""

from __future__ import annotations

import argparse
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from harness import candidates, integrity, quixbugs

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--programs")
    parser.add_argument("--seeds", default="11,12,13")
    parser.add_argument("--examples", type=int, default=2000)
    parser.add_argument("--jobs", type=int, default=5)
    args = parser.parse_args(argv)
    pin = integrity.load_pin(PROJECT_ROOT, "quixbugs")
    integrity.check(pin)
    bench = pin.path.resolve()
    eligible, excluded = quixbugs.e1_programs(PROJECT_ROOT)
    programs = args.programs.split(",") if args.programs else eligible
    for program, reason in excluded.items():
        print(f"skipped {program}: {reason[:120]}")
    runs = [{"name": "l1", "suite": "l1"}] + [
        {"name": f"l2@{s}", "suite": "l2", "seed": int(s), "max_examples": args.examples}
        for s in args.seeds.split(",")]

    with tempfile.TemporaryDirectory(prefix="ael-oracle-check-") as tmp:
        frozen = Path(tmp) / "snapshot"
        candidates.snapshot(frozen)

        def one(program):
            versions = [(f"{program}-correct", (bench / "correct_python_programs" / f"{program}.py").read_text()),
                        (f"{program}-buggy", (bench / "python_programs" / f"{program}.py").read_text())]
            return program, candidates.run_program(program, versions, runs, bench, Path(tmp) / program, frozen,
                                                   wall_s=180)

        failures = 0
        with ThreadPoolExecutor(args.jobs) as pool:
            for program, results in pool.map(one, programs):
                bad = [r for r in results if r.candidate_id.endswith("-correct") and r.status != "survived"]
                failures += bool(bad)
                caught = " ".join(f"{r.run}:{r.status[0]}" for r in results if r.candidate_id.endswith("-buggy"))
                slowest = max(r.seconds for r in results if r.candidate_id.endswith("-correct"))
                print(f"{program:28} correct {'OK ' if not bad else 'BAD'} {slowest:5.1f}s | buggy {caught}", flush=True)
                for r in bad:
                    print(f"    {r.run} exit={r.exit_code}: {r.first_failure[:400]}")
    print(f"\n{len(programs) - failures}/{len(programs)} oracles accept their correct version")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
