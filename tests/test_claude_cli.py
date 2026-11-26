import json
from pathlib import Path

import pytest

from agent import claude_cli
from harness.sandbox import SandboxResult

CFG = claude_cli.AgentConfig(model="claude-sonnet-5-5", max_turns=5, max_budget_usd=0.5)
# Trimmed from a real offline run of the pinned CLI with no key: note subtype "success".
NOT_LOGGED_IN = {"type": "result", "subtype": "success", "is_error": True, "terminal_reason": "api_error",
                 "result": "Not logged in · Please run /login", "total_cost_usd": 0, "num_turns": 1,
                 "duration_ms": 39, "duration_api_ms": 0, "usage": {"input_tokens": 0}, "modelUsage": {}}


def test_command_is_bare_headless_and_has_no_web_tools():
    argv = claude_cli.build_command(CFG, "fix it", json_schema={"type": "object"})
    assert argv[:4] == ["claude", "--bare", "-p", "fix it"]
    assert argv[argv.index("--output-format") + 1] == "stream-json" and "--verbose" in argv
    tools = argv[argv.index("--tools") + 1].split(",")
    assert "WebFetch" not in tools and "WebSearch" not in tools
    assert argv[argv.index("--permission-mode") + 1] == "dontAsk"
    assert argv[argv.index("--max-budget-usd") + 1] == "0.5"
    assert json.loads(argv[argv.index("--json-schema") + 1]) == {"type": "object"}
    assert "--no-session-persistence" in argv


def test_load_secrets_reads_only_allowlisted_names(tmp_path: Path):
    env = tmp_path / ".env"
    env.write_text("ANTHROPIC_API_KEY='k'\nANTHROPIC_BASE_URL=\nOTHER=x\n# c\n")
    assert claude_cli.load_secrets(env) == {"ANTHROPIC_API_KEY": "k"}
    env.write_text("ANTHROPIC_API_KEY=\n")
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        claude_cli.load_secrets(env)


def test_error_result_is_not_ok_despite_success_subtype():
    init = {"type": "system", "subtype": "init", "model": "claude-sonnet-5-5", "tools": ["Bash", "Read"]}
    stream = json.dumps(init) + "\n" + json.dumps(NOT_LOGGED_IN) + "\n"
    result = claude_cli.parse_result(SandboxResult(1, stream, "", 1.2))
    assert not result.ok and result.terminal_reason == "api_error" and result.cost_usd == 0.0
    assert result.transcript == stream
    assert result.session["tools"] == ["Bash", "Read"] and result.session["model"] == "claude-sonnet-5-5"


def test_last_result_message_wins():
    first = dict(NOT_LOGGED_IN, result="first")
    last = dict(NOT_LOGGED_IN, is_error=False, result="second", total_cost_usd=0.2)
    stream = "\n".join(json.dumps(m) for m in (first, {"type": "system"}, last))
    result = claude_cli.parse_result(SandboxResult(0, stream, "", 1.0))
    assert result.ok and result.text == "second" and result.cost_usd == 0.2


def test_missing_result_message_is_reported():
    assert claude_cli.parse_result(SandboxResult(None, "", "killed", 900.0)).terminal_reason == "sandbox_timeout"
    assert claude_cli.parse_result(SandboxResult(2, "boom\n", "", 1.0)).terminal_reason == "no_result_message"
