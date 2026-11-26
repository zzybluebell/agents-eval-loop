"""Build A2: decontaminated defects that QuixBugs' own tests miss but the differential test catches.

    python -m harness.a2 results/e1/<run_id>.jsonl [--target 40] [--max-per-program 3]

Qualifying (BRIEF section 4, A2): mutants of a correct program that pass every original
test (l1 survived) and that the differential test kills (l2b at some seed, or the heavy
run). Each gets a shrunk counterexample by re-running l2b with the seed and example count
that killed it, shrinking on. If more than --target qualify, at most --max-per-program per
program are kept, picked with random.Random(SEED); every qualifying mutant is listed in
a2_all.jsonl either way. Writes benchmarks/track_a_mutants/a2.jsonl.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from harness import candidates, integrity, mutants

SEED = 20261126
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "benchmarks" / "track_a_mutants"


def qualifying(e1_log: Path) -> list[dict]:
    records = [json.loads(line) for line in e1_log.read_text().splitlines()]
    return [r for r in records if r["kind"] == "candidate" and r["role"] == "mutant"
            and r["status"].get("l1") == "survived" and _killing_run(r) is not None]


def _killing_run(record: dict) -> dict | None:
    """The l2b run (seed, examples) that killed it; None if no differential run did."""
    for name, status in sorted(record["status"].items()):
        if status == "killed" and name.startswith("l2b@"):
            return {"seed": int(name.partition("@")[2]), "max_examples": 200}
    if record["status"].get("heavy") == "killed":
        return {"seed": 99, "max_examples": 2000}
    return None


def select(found: list[dict], target: int, per_program: int) -> list[dict]:
    if len(found) <= target:
        return found
    by_program = defaultdict(list)
    for record in found:
        by_program[record["program"]].append(record)
    rng = random.Random(SEED)
    picked = []
    for program in sorted(by_program):
        group = sorted(by_program[program], key=lambda r: r["candidate_id"])
        picked += rng.sample(group, min(per_program, len(group)))
    return sorted(picked, key=lambda r: r["candidate_id"])


def counterexample(xml: Path) -> str:
    """The shrunk failing input and the assertion, from the failure text in the JUnit report."""
    if not xml.exists():
        return ""
    for case in ET.parse(xml).getroot().iter("testcase"):
        for child in case:
            text = re.sub(r"\nE ", "\n  ", child.text or "")
            start = text.rfind("Failing test case")
            message = (child.get("message") or "").split("\n")[0]
            return (message + "\n" + (text[start:start + 1500] if start >= 0 else "")).strip()
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("e1_log", type=Path)
    parser.add_argument("--target", type=int, default=40)
    parser.add_argument("--max-per-program", type=int, default=3)
    args = parser.parse_args(argv)
    pin = integrity.load_pin(PROJECT_ROOT, "quixbugs")
    integrity.check(pin)
    bench = pin.path.resolve()
    found = qualifying(args.e1_log)
    chosen = select(found, args.target, args.max_per_program)
    programs = sorted({r["program"] for r in chosen})
    pool = {m.mutant_id: m for p, ms in mutants.load_pool(bench, programs).items() for m in ms}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "a2_all.jsonl").open("w") as handle:
        for r in found:
            handle.write(json.dumps({k: r[k] for k in ("candidate_id", "program", "operator", "line", "status")}) + "\n")

    with tempfile.TemporaryDirectory(prefix="ael-a2-") as tmp, (OUT_DIR / "a2.jsonl").open("w") as out:
        frozen = Path(tmp) / "snapshot"
        candidates.snapshot(frozen)
        for index, record in enumerate(chosen):
            run = {"name": "cex", "suite": "l2b", "shrink": True, **_killing_run(record)}
            mutant = pool[record["candidate_id"]]
            work = Path(tmp) / f"m{index}"
            result = candidates.run_program(record["program"], [(mutant.mutant_id, mutant.source)], [run],
                                            bench, work, frozen, wall_s=300)[0]
            out.write(json.dumps({"program": record["program"], **asdict(mutant), "source_e1": args.e1_log.name,
                                  "checks": record["status"], "counterexample_run": run,
                                  "counterexample_reproduced": result.status == "killed",
                                  "counterexample": counterexample(work / "out" / f"{mutant.mutant_id}.cex.xml")}) + "\n")
            print(f"{mutant.mutant_id:32} reproduced={result.status == 'killed'}", flush=True)
    print(f"\n{len(found)} mutants qualify; {len(chosen)} written to {OUT_DIR / 'a2.jsonl'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
