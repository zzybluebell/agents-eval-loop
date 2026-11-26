"""Generate mutants of a program with cosmic-ray, without running anything.

cosmic-ray (pinned in requirements-dev.txt) only enumerates and applies mutations here:
`init` scans the source, `dump` lists the work items, `apply` rewrites one copy per
item. Executing mutants is the sandbox's job. The benchmark file is copied first, so the
original is never touched.
"""

from __future__ import annotations

import difflib
import json
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
COSMIC_RAY = PROJECT_ROOT / ".venv" / "bin" / "cosmic-ray"
POOL_FILE = PROJECT_ROOT / "benchmarks" / "track_a_mutants" / "pool.jsonl"
_CONFIG = """[cosmic-ray]
module-path = "{module}"
timeout = 10.0
excluded-modules = []
test-command = "false"

[cosmic-ray.distributor]
name = "local"
"""


@dataclass(frozen=True)
class Mutant:
    mutant_id: str
    operator: str
    occurrence: int
    line: int
    diff: str
    source: str


def generate(program: str, source_file: Path, jobs: int = 8) -> list[Mutant]:
    """Every distinct mutant of `source_file`, in a stable order; no-ops and duplicates dropped."""
    original = source_file.read_text()
    with tempfile.TemporaryDirectory(prefix="ael-mut-") as tmp:
        work = Path(tmp)
        (work / f"{program}.py").write_text(original)
        (work / "cr.toml").write_text(_CONFIG.format(module=f"{program}.py"))
        _cosmic(work, "init", "cr.toml", "session.sqlite")
        items = sorted(_work_items(work), key=lambda m: (m["start_pos"], m["operator_name"], m["occurrence"]))
        with ThreadPoolExecutor(jobs) as pool:
            sources = list(pool.map(lambda m: _apply(work, program, original, m), items))
    seen, mutants = {original}, []
    for item, source in zip(items, sources):
        if source in seen:
            continue
        seen.add(source)
        diff = "".join(difflib.unified_diff(original.splitlines(True), source.splitlines(True),
                                            f"correct/{program}.py", f"mutant/{program}.py", n=1))
        mutants.append(Mutant(f"{program}-m{len(mutants):03d}", item["operator_name"], item["occurrence"],
                              item["start_pos"][0], diff, source))
    return mutants


def load_pool(bench: Path, programs: list[str]) -> dict[str, list[Mutant]]:
    """Mutants per program from POOL_FILE; programs missing from it are generated and appended."""
    pool: dict[str, list[Mutant]] = {}
    if POOL_FILE.exists():
        for line in POOL_FILE.read_text().splitlines():
            record = json.loads(line)
            pool.setdefault(record.pop("program"), []).append(Mutant(**record))
    missing = [p for p in programs if p not in pool]
    if missing:
        POOL_FILE.parent.mkdir(parents=True, exist_ok=True)
        with POOL_FILE.open("a") as handle:
            for program in missing:
                pool[program] = generate(program, bench / "correct_python_programs" / f"{program}.py")
                for mutant in pool[program]:
                    handle.write(json.dumps({"program": program, **asdict(mutant)}) + "\n")
    return {p: pool[p] for p in programs}


def _work_items(work: Path) -> list[dict]:
    lines = _cosmic(work, "dump", "session.sqlite").splitlines()
    return [mutation for line in lines if line.strip() for mutation in json.loads(line)[0]["mutations"]]


def _apply(work: Path, program: str, original: str, item: dict) -> str:
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        target = Path(tmp) / f"{program}.py"
        target.write_text(original)
        shutil.copyfile(work / "cr.toml", Path(tmp) / "cr.toml")
        _cosmic(Path(tmp), "apply", f"{program}.py", item["operator_name"], str(item["occurrence"]))
        return target.read_text()


def _cosmic(cwd: Path, *args: str) -> str:
    proc = subprocess.run([str(COSMIC_RAY), *args], cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"cosmic-ray {' '.join(args)} failed: {proc.stderr.strip()[-500:]}")
    return proc.stdout
