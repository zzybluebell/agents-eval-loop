"""Run one command in a throwaway Docker container.

Everything that executes benchmark or candidate code goes through here, so the
isolation rules live in one place: no network, read-only root filesystem,
read-only inputs, capped CPU / memory / process count / wall time.
"""

from __future__ import annotations

import os
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

# The docker CLI needs these to find its daemon; nothing else from the host leaks through.
_DOCKER_CLIENT_ENV = {"PATH", "HOME", "USER", "TMPDIR"}


@dataclass(frozen=True)
class Mount:
    host: Path
    target: str
    read_only: bool = True

    def arg(self) -> str:
        suffix = ":ro" if self.read_only else ""
        return f"{self.host.resolve()}:{self.target}{suffix}"


@dataclass(frozen=True)
class Limits:
    cpus: str = "1"
    memory: str = "1g"
    pids: int = 256
    wall_seconds: float = 300.0


@dataclass(frozen=True)
class Sandbox:
    image: str
    mounts: tuple[Mount, ...] = ()
    limits: Limits = field(default_factory=Limits)
    env: tuple[tuple[str, str], ...] = ()
    # Names copied from the host environment given to run(); values never touch argv.
    secret_env: tuple[str, ...] = ()
    tmpfs: tuple[str, ...] = ("/work", "/tmp")
    workdir: str = "/work"
    network: bool = False
    platform: str | None = None  # e.g. "linux/amd64" for images with no arm64 build


@dataclass(frozen=True)
class SandboxResult:
    exit_code: int | None  # None when the wall clock ran out and the container was killed
    stdout: str
    stderr: str
    wall_seconds: float

    @property
    def timed_out(self) -> bool:
        return self.exit_code is None


def build_argv(box: Sandbox, command: list[str], name: str) -> list[str]:
    """The exact `docker run` invocation; kept pure so the isolation flags are testable."""
    lim = box.limits
    argv = [
        "docker", "run", "--rm", "--name", name,
        "--cpus", lim.cpus, "--memory", lim.memory, "--pids-limit", str(lim.pids),
        "--read-only", "--security-opt", "no-new-privileges", "--cap-drop", "ALL",
        "-w", box.workdir,
    ]
    if box.platform:
        argv += ["--platform", box.platform]
    if not box.network:
        argv += ["--network", "none"]
    for path in box.tmpfs:
        argv += ["--tmpfs", f"{path}:rw,exec,mode=1777"]
    for mount in box.mounts:
        argv += ["-v", mount.arg()]
    for key, value in box.env:
        argv += ["-e", f"{key}={value}"]
    for key in box.secret_env:
        argv += ["-e", key]
    return argv + [box.image, *command]


def run(box: Sandbox, command: list[str], secrets: dict[str, str] | None = None) -> SandboxResult:
    """`secrets` supplies the values for box.secret_env via the docker client's environment."""
    name = f"ael-{uuid.uuid4().hex[:12]}"
    argv = build_argv(box, command, name)
    missing = set(box.secret_env) - set(secrets or {})
    if missing:
        raise ValueError(f"missing values for secret env {sorted(missing)}")
    client_env = {k: v for k, v in os.environ.items() if k in _DOCKER_CLIENT_ENV or k.startswith("DOCKER_")}
    client_env.update(secrets or {})
    start = time.monotonic()
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, env=client_env,
                              timeout=box.limits.wall_seconds)
    except subprocess.TimeoutExpired as exc:
        subprocess.run(["docker", "kill", name], capture_output=True, check=False)
        return SandboxResult(None, _text(exc.stdout), _text(exc.stderr), time.monotonic() - start)
    return SandboxResult(proc.returncode, proc.stdout, proc.stderr, time.monotonic() - start)


def _text(data: bytes | str | None) -> str:
    if data is None:
        return ""
    return data if isinstance(data, str) else data.decode(errors="replace")
