"""Structured run logs: one JSONL file per run, one JSON object per line.

The first line (kind="run_start") carries every version and parameter needed to
reproduce the run; later lines are results; the last line (kind="run_end") says
whether the run finished. A log without run_end is an interrupted run.
"""

from __future__ import annotations

import json
import platform
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]


class RunLog:
    def __init__(self, path: Path, run_id: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.run_id = run_id
        self._file = path.open("x", encoding="utf-8")  # never append to an old run

    def write(self, kind: str, **fields: Any) -> None:
        record = {"ts": datetime.now(timezone.utc).isoformat(), "run_id": self.run_id, "kind": kind, **fields}
        self._file.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        self._file.flush()

    def close(self) -> None:
        self._file.close()


def versions(project_root: Path, images: list[str]) -> dict[str, Any]:
    """Code, image and host versions recorded at the start of every run."""
    return {
        "harness_commit": _git(project_root, "rev-parse", "HEAD") or "no-commit-yet",
        "harness_dirty": bool(_git(project_root, "status", "--porcelain", "--ignore-submodules=dirty")),
        "images": {image: _image_info(image) for image in images},
        "host": {"platform": platform.platform(), "python": platform.python_version(),
                 "docker": _run(["docker", "version", "--format", "{{.Server.Version}}"])},
    }


def _image_info(image: str) -> dict[str, str]:
    return {"id": _run(["docker", "image", "inspect", "--format", "{{.Id}}", image])}


def _git(path: Path, *args: str) -> str:
    return _run(["git", "-C", str(path), *args])


def _run(argv: list[str]) -> str:
    proc = subprocess.run(argv, capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""
