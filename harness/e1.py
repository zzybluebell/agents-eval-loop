"""E1 check strength: which checks kill which mutants of the correct QuixBugs programs.

    python -m harness.e1 [--programs gcd,lis] [--seeds 1,2,3] [--jobs 5]

Candidates per program: the correct version (control: must survive every check, otherwise
the oracle rejects correct code), QuixBugs' buggy version (A1), and every cosmic-ray mutant
of the correct version. Pass 1 runs l1, l1v and, per seed, l2a and l2b at 200 examples.
Pass 2 gives mutants that survived all of that a heavy differential run (2,000 examples,
its own seed); survivors of pass 2 are "suspected equivalent". Scores: harness.e1_report.
"""

from __future__ import annotations

import argparse
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from harness import candidates, integrity, mutants, quixbugs, split
from harness.runlog import RunLog, new_run_id, versions

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS = PROJECT_ROOT / "results" / "e1"
EXAMPLES, HEAVY_EXAMPLES, HEAVY_SEED = 200, 2000, 99
CHUNK = 25


def pass1_runs(seeds: list[int]) -> list[dict]:
    """l2@<seed> is one process reported as l2a@<seed> and l2b@<seed> (see harness.candidates)."""
    runs = [{"name": "l1", "suite": "l1"}, {"name": "l1v", "suite": "l1v"}]
    return runs + [{"name": f"l2@{seed}", "suite": "l2", "seed": seed, "max_examples": EXAMPLES}
                   for seed in seeds]


HEAVY_RUN = {"name": "heavy", "suite": "l2b", "seed": HEAVY_SEED, "max_examples": HEAVY_EXAMPLES}


def candidates_for(bench: Path, program: str, pool: list[mutants.Mutant]) -> list[tuple[str, str, dict]]:
    """(id, source, metadata) for the two controls and every mutant."""
    controls = [(f"{program}-correct", (bench / "correct_python_programs" / f"{program}.py").read_text(), {"role": "correct"}),
                (f"{program}-buggy", (bench / "python_programs" / f"{program}.py").read_text(), {"role": "buggy"})]
    return controls + [(m.mutant_id, m.source, {"role": "mutant", "operator": m.operator, "line": m.line})
                       for m in pool]


def evaluate(bench: Path, program: str, items: list, runs: list[dict], visible: list[str], work: Path,
             frozen: Path):
    """Run `items` through `runs` in chunks; {candidate id: {run name: RunResult}}."""
    out: dict[str, dict] = {}
    for index in range(0, len(items), CHUNK):
        chunk = [(cid, src) for cid, src, _ in items[index:index + CHUNK]]
        for result in candidates.run_program(program, chunk, runs, bench, work / f"chunk{index // CHUNK}",
                                             frozen, visible=visible):
            out.setdefault(result.candidate_id, {})[result.run] = result
    return out


def run_program(bench: Path, program: str, pool: list, seeds: list[int], visible: list[str], work: Path,
                frozen: Path):
    items = candidates_for(bench, program, pool)
    results = evaluate(bench, program, items, pass1_runs(seeds), visible, work / "pass1", frozen)
    survivors = [it for it in items if it[2]["role"] == "mutant"
                 and all(r.status == "survived" for r in results[it[0]].values())]
    if survivors:
        heavy = evaluate(bench, program, survivors, [HEAVY_RUN], visible, work / "pass2", frozen)
        for cid, by_run in heavy.items():
            results[cid].update(by_run)
    return items, results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--programs", help="comma-separated (default: every program with an oracle)")
    parser.add_argument("--seeds", default="1,2,3")
    parser.add_argument("--jobs", type=int, default=5)
    args = parser.parse_args(argv)

    pin = integrity.load_pin(PROJECT_ROOT, "quixbugs")
    integrity.check(pin)
    bench = pin.path.resolve()
    eligible, excluded = quixbugs.e1_programs(PROJECT_ROOT)
    programs = args.programs.split(",") if args.programs else eligible
    if not_eligible := sorted(set(programs) - set(eligible)):
        parser.error(f"not eligible for E1 (no oracle, or reference_issues.json excludes it): {not_eligible}")
    seeds = [int(s) for s in args.seeds.split(",")]
    pool = mutants.load_pool(bench, programs)
    visible = split.load()

    run_id = new_run_id()
    work_root = RESULTS / "raw" / run_id
    frozen = work_root / "snapshot"
    oracle_hash = candidates.snapshot(frozen)
    log = RunLog(RESULTS / f"{run_id}.jsonl", run_id)
    log.write("run_start", experiment="E1-check-strength", programs=programs, seeds=seeds,
              runs=pass1_runs(seeds) + [HEAVY_RUN], chunk=CHUNK, split_seed=split.SEED,
              oracle_snapshot_sha256=oracle_hash, excluded=excluded, benchmark={"name": pin.name, "commit": pin.commit},
              mutants={p: len(pool[p]) for p in programs}, versions=versions(PROJECT_ROOT, [candidates.IMAGE]))
    started = time.monotonic()

    def one(program):
        return program, run_program(bench, program, pool[program], seeds,
                                    visible[program]["visible"], work_root / program, frozen)

    with ThreadPoolExecutor(args.jobs) as executor:
        for program, (items, results) in executor.map(one, programs):
            for cid, _, meta in items:
                by_run = results[cid]
                log.write("candidate", program=program, candidate_id=cid, **meta,
                          status={name: r.status for name, r in by_run.items()},
                          failures={name: r.first_failure for name, r in by_run.items() if r.first_failure},
                          seconds=round(sum({r.process: r.seconds for r in by_run.values()}.values()), 2))
            print(f"{program:28} {len(items) - 2:4} mutants done", flush=True)
    log.write("run_end", seconds=round(time.monotonic() - started, 1))
    log.close()
    print(f"\nrun {run_id} -> {log.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
