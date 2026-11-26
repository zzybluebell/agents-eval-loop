"""The agent under test: Claude Code in headless mode, `claude --bare -p`, inside a sandbox.

Isolation: --bare skips hooks, plugins, MCP servers, CLAUDE.md and auto memory; the
container holds only the task workspace; the only host values passed in are the ones
named in SECRET_NAMES, read from the project's .env. Web tools are not in --tools.

Cost: every real call spends API credit. Experiments call run() only within a budget
that zzy has approved; phase 0 exercises it offline (no network, no key, zero cost).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from harness import sandbox

CLI_VERSION = "2.1.326"  # npm dist-tag "stable" on 2026-11-26
IMAGE = f"ael-agent-claude:{CLI_VERSION}"
TASK_MOUNT = "/work/task"
SECRET_NAMES = ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL")
REQUIRED_SECRETS = ("ANTHROPIC_API_KEY",)


@dataclass(frozen=True)
class AgentConfig:
    model: str  # a full model ID, never an alias, so runs months apart stay comparable
    max_turns: int = 30
    max_budget_usd: float = 1.0  # per call; Claude Code checks it against its own estimate
    # --bare exposes only Bash, Read and Edit (seen in the init event, CLI 2.1.326); naming
    # more tools is silently ignored, so the config lists exactly what the agent gets.
    tools: tuple[str, ...] = ("Bash", "Read", "Edit")
    effort: str | None = None
    wall_seconds: float = 900.0


@dataclass(frozen=True)
class AgentResult:
    ok: bool
    terminal_reason: str
    text: str
    structured_output: Any
    cost_usd: float  # Claude Code's client-side estimate, not the bill
    num_turns: int
    duration_ms: int
    duration_api_ms: int
    usage: dict = field(default_factory=dict)
    model_usage: dict = field(default_factory=dict)
    permission_denials: list = field(default_factory=list)
    exit_code: int | None = None
    wall_seconds: float = 0.0
    raw: dict = field(default_factory=dict)  # the final result message
    transcript: str = ""  # every stream-json line, kept for the evidence pack and trace reading
    session: dict = field(default_factory=dict)  # what the CLI actually ran with (init event)


def build_command(cfg: AgentConfig, prompt: str, json_schema: dict | None = None) -> list[str]:
    tools = ",".join(cfg.tools)
    argv = [
        "claude", "--bare", "-p", prompt, "--output-format", "stream-json", "--verbose",
        "--model", cfg.model, "--max-turns", str(cfg.max_turns),
        "--max-budget-usd", f"{cfg.max_budget_usd:g}",
        "--tools", tools, "--allowedTools", tools, "--permission-mode", "dontAsk",
        "--no-session-persistence",
    ]
    if cfg.effort:
        argv += ["--effort", cfg.effort]
    if json_schema is not None:
        argv += ["--json-schema", json.dumps(json_schema, separators=(",", ":"))]
    return argv


def load_secrets(env_file: Path) -> dict[str, str]:
    """Read only SECRET_NAMES from a KEY=VALUE file; empty values count as unset."""
    values: dict[str, str] = {}
    for line in env_file.read_text().splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key in SECRET_NAMES and value.strip():
            values[key] = value.strip().strip('"').strip("'")
    missing = [name for name in REQUIRED_SECRETS if name not in values]
    if missing:
        raise ValueError(f"{env_file} is missing {missing}")
    return values


def run(task_dir: Path, prompt: str, cfg: AgentConfig, secrets: dict[str, str],
        json_schema: dict | None = None, network: bool = True) -> AgentResult:
    box = sandbox.Sandbox(
        image=IMAGE, network=network, workdir=TASK_MOUNT,
        env=(("HOME", "/tmp"), ("DISABLE_AUTOUPDATER", "1"), ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "1")),
        secret_env=tuple(sorted(secrets)),
        mounts=(sandbox.Mount(task_dir, TASK_MOUNT, read_only=False),),
        limits=sandbox.Limits(cpus="2", memory="2g", wall_seconds=cfg.wall_seconds),
    )
    result = sandbox.run(box, build_command(cfg, prompt, json_schema), secrets)
    return parse_result(result)


_SESSION_KEYS = ("model", "tools", "permissionMode", "claude_code_version", "apiKeySource", "mcp_servers")


def _scan(stdout: str) -> tuple[dict, dict | None]:
    """(init event fields, last result message). Other events can follow a result."""
    session, last = {}, None
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            session = {k: event.get(k) for k in _SESSION_KEYS}
        elif event.get("type") == "result":
            last = event
    return session, last


def parse_result(result: sandbox.SandboxResult) -> AgentResult:
    """`is_error` is the success signal: failed runs can still report subtype "success"."""
    session, raw = _scan(result.stdout)
    if raw is None:
        reason = "sandbox_timeout" if result.timed_out else "no_result_message"
        return AgentResult(False, reason, (result.stdout + result.stderr)[-2000:], None, 0.0, 0, 0, 0,
                           exit_code=result.exit_code, wall_seconds=result.wall_seconds,
                           transcript=result.stdout, session=session)
    return AgentResult(
        ok=not raw.get("is_error", True),
        terminal_reason=str(raw.get("terminal_reason") or raw.get("subtype") or ""),
        text=str(raw.get("result") or ""),
        structured_output=raw.get("structured_output"),
        cost_usd=float(raw.get("total_cost_usd") or 0.0),
        num_turns=int(raw.get("num_turns") or 0),
        duration_ms=int(raw.get("duration_ms") or 0),
        duration_api_ms=int(raw.get("duration_api_ms") or 0),
        usage=raw.get("usage") or {},
        model_usage=raw.get("modelUsage") or {},
        permission_denials=raw.get("permission_denials") or [],
        exit_code=result.exit_code,
        wall_seconds=round(result.wall_seconds, 2),
        raw=raw,
        transcript=result.stdout,
        session=session,
    )
