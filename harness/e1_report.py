"""Score an E1 run: mutation score per check combination, per program and pooled.

    python -m harness.e1_report results/e1/<run_id>.jsonl

Denominator: mutants some check killed. A mutant nothing killed (original tests, every L2
seed, the heavy differential) is "suspected equivalent" and left out, as are mutants with
a harness error. Checks that depend on a seed are reported as mean [min-max] over seeds.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

CHECKS = {  # name -> runs that make up the check; {s} is a Hypothesis seed
    "L1v": ["l1v"],
    "L1all": ["l1"],
    "L2a": ["l2a@{s}"],
    "L2b": ["l2b@{s}"],
    "L1v+L2a": ["l1v", "l2a@{s}"],
    "L1v+L2a+L2b": ["l1v", "l2a@{s}", "l2b@{s}"],
}


def load(log: Path) -> tuple[dict, list[dict]]:
    records = [json.loads(line) for line in log.read_text().splitlines()]
    return records[0], [r for r in records if r["kind"] == "candidate"]


def killed(status: dict, check: str, seed: int) -> bool:
    return any(status.get(run.format(s=seed)) == "killed" for run in CHECKS[check])


def classify(mutant: dict) -> str:
    statuses = mutant["status"].values()
    if "tool_error" in statuses:
        return "tool_error"
    return "killed_by_something" if "killed" in statuses else "suspected_equivalent"


def scores(mutants: list[dict], seeds: list[int]) -> dict[str, list[float]]:
    live = [m for m in mutants if classify(m) == "killed_by_something"]
    if not live:
        return {check: [] for check in CHECKS}
    return {check: [sum(killed(m["status"], check, s) for m in live) / len(live) for s in seeds]
            for check in CHECKS}


def fmt(values: list[float]) -> str:
    if not values:
        return "-"
    mean = sum(values) / len(values)
    if max(values) - min(values) < 1e-9:
        return f"{mean:.1%}"
    return f"{mean:.1%} [{min(values):.1%}-{max(values):.1%}]"


def report(log: Path) -> str:
    start, candidates = load(log)
    seeds = start["seeds"]
    by_program = defaultdict(list)
    for c in candidates:
        by_program[c["program"]].append(c)
    header = ["program", "mutants", "equiv?", "tool_err", *CHECKS]
    rows, problems, a1 = [], [], []
    for program, cands in sorted(by_program.items()):
        mutants = [c for c in cands if c["role"] == "mutant"]
        correct = next(c for c in cands if c["role"] == "correct")
        buggy = next(c for c in cands if c["role"] == "buggy")
        if any(v != "survived" for v in correct["status"].values()):
            problems.append(f"{program}: correct version rejected by {correct['status']}")
        a1.append((program, {ch: sum(killed(buggy["status"], ch, s) for s in seeds) for ch in CHECKS}))
        kinds = [classify(m) for m in mutants]
        rows.append([program, len(mutants), kinds.count("suspected_equivalent"), kinds.count("tool_error"),
                     *map(fmt, scores(mutants, seeds).values())])
    pooled = [c for c in candidates if c["role"] == "mutant"]
    kinds = [classify(m) for m in pooled]
    rows.append(["ALL (pooled)", len(pooled), kinds.count("suspected_equivalent"), kinds.count("tool_error"),
                 *map(fmt, scores(pooled, seeds).values())])
    _write_csv(log.with_suffix(".summary.csv"), header, rows)
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]
    lines += ["", f"A1 (QuixBugs bug) caught, out of {len(seeds)} seeds:"]
    lines += [f"- {p}: " + ", ".join(f"{ch} {n}/{len(seeds)}" for ch, n in counts.items()) for p, counts in a1]
    lines += ["", "Control problems:"] + (problems or ["none: every correct version passed every check"])
    return "\n".join(lines)


def _write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    args = parser.parse_args(argv)
    text = report(args.log)
    args.log.with_suffix(".report.md").write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
