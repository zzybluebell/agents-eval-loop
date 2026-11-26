"""End-to-end checks against the real sandbox images. No network, no API key, no cost."""

import shutil
import subprocess
from pathlib import Path

import pytest

from agent import claude_cli
from harness import candidates, l1, workspace
from verifier import dafny

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "verifier" / "examples"


def _image_present(image: str) -> bool:
    if shutil.which("docker") is None:
        return False
    return subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode == 0


needs = lambda image: pytest.mark.skipif(not _image_present(image), reason=f"docker image {image} not built")


@needs(claude_cli.IMAGE)
def test_agent_offline_without_key_fails_cleanly_at_zero_cost(tmp_path: Path):
    cfg = claude_cli.AgentConfig(model="claude-sonnet-5-5", max_turns=1, max_budget_usd=0.01, wall_seconds=120)
    result = claude_cli.run(tmp_path, "say hi", cfg, secrets={}, network=False)
    assert not result.ok and result.terminal_reason == "api_error"
    assert result.cost_usd == 0.0 and result.model_usage == {}


@needs(candidates.IMAGE)
def test_candidate_runner_separates_correct_from_buggy(tmp_path: Path):
    bench = (ROOT / "benchmarks" / "quixbugs").resolve()
    frozen = tmp_path / "snapshot"
    candidates.snapshot(frozen)
    versions = [("gcd-correct", (bench / "correct_python_programs" / "gcd.py").read_text()),
                ("gcd-buggy", (bench / "python_programs" / "gcd.py").read_text())]
    runs = [{"name": "l1", "suite": "l1"}, {"name": "l2@1", "suite": "l2", "seed": 1, "max_examples": 50}]
    status = {(r.candidate_id, r.run): r.status
              for r in candidates.run_program("gcd", versions, runs, bench, tmp_path / "work", frozen)}
    assert {k: v for k, v in status.items() if k[0] == "gcd-correct"} == {
        ("gcd-correct", "l1"): "survived", ("gcd-correct", "l2a@1"): "survived", ("gcd-correct", "l2b@1"): "survived"}
    assert {v for k, v in status.items() if k[0] == "gcd-buggy"} == {"killed"}


@needs(l1.IMAGE)
def test_l1_on_untouched_buggy_workspace_matches_baseline(tmp_path: Path):
    ws = workspace.build_quixbugs(ROOT / "benchmarks" / "quixbugs", "gcd", tmp_path / "task")
    _, cases = l1.run_tests(ws.root, ws.test_file, tmp_path / "out")
    outcomes = sorted(c.outcome for c in cases)
    assert outcomes == ["failed"] * 5 + ["passed"]  # same 1/6 as the E0 baseline for gcd
    assert workspace.tampered(ws) == []


@needs(dafny.IMAGE)
@pytest.mark.parametrize("name,status,findings", [
    ("abs_correct", "verified", 0),
    ("abs_wrong", "not_proved", 0),
    ("abs_assume", "warnings", 1),
    ("abs_axiom", "verified", 1),  # verifies cleanly: only the audit catches it
])
def test_dafny_examples(name, status, findings):
    path = EXAMPLES / f"{name}.dfy"
    assert dafny.verify(path, time_limit_s=30).status == status
    assert dafny.audit(path).findings == findings
