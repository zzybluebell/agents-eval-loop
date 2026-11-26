"""Refuse to run on a benchmark that is not exactly the pinned, untouched checkout."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

PINS_FILE = Path("benchmarks/pins.json")


class IntegrityError(RuntimeError):
    pass


@dataclass(frozen=True)
class Pin:
    name: str
    path: Path
    url: str
    commit: str


def load_pin(project_root: Path, name: str) -> Pin:
    pins = json.loads((project_root / PINS_FILE).read_text())
    if name not in pins:
        raise IntegrityError(f"no pin for benchmark {name!r} in {PINS_FILE}")
    entry = pins[name]
    return Pin(name, project_root / entry["path"], entry["url"], entry["commit"])


def check(pin: Pin) -> None:
    """HEAD must equal the pinned commit and the tree must have no changes or stray files."""
    head = _git(pin.path, "rev-parse", "HEAD")
    if head != pin.commit:
        raise IntegrityError(f"{pin.name}: HEAD is {head}, pinned {pin.commit}")
    status = _git(pin.path, "status", "--porcelain", "--untracked-files=all", "--ignored")
    if status:
        first = status.splitlines()[0]
        raise IntegrityError(f"{pin.name}: checkout is modified ({first!r} ...)")


def _git(path: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise IntegrityError(f"git {' '.join(args)} failed in {path}: {proc.stderr.strip()}")
    return proc.stdout.strip()
