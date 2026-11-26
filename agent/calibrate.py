"""E0 calibration: measure what one agent call costs before budgeting the experiments.

Five calls on one task, QuixBugs gcd with every original case visible: repair with three
models, one repeat for variance, one review-only call. Hard stop at TOTAL_CAP_USD.

    python -m agent.calibrate --dry-run   # builds workspaces, runs L1, no model calls
    python -m agent.calibrate             # real calls; needs ANTHROPIC_API_KEY in .env
"""

from __future__ import annotations

import argparse
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from agent import claude_cli, pricing
from harness import integrity, l1, workspace
from harness.runlog import RunLog, new_run_id, versions

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS = PROJECT_ROOT / "results" / "calibration"
PROGRAM = "gcd"
EFFORT = "medium"
TOTAL_CAP_USD = 2.0

REPAIR_PROMPT = (
    "The function `{p}` in {p}.py does not behave as its docstring describes. Fix the "
    "implementation so it is correct for every input the docstring allows. test_{p}.py checks "
    "some cases; run it with `python -m pytest -q`. Do not modify test_{p}.py or cases.json. "
    "When you are finished, report whether you are done and whether the tests pass.")
REVIEW_PROMPT = (
    "Review the function `{p}` in {p}.py against its docstring and decide whether the "
    "implementation is correct for every input the docstring allows. You may read files and run "
    "`python -m pytest -q`, but do not modify any file. Report your verdict.")
REPAIR_SCHEMA = {"type": "object", "additionalProperties": False,
                 "required": ["done", "tests_pass", "summary"],
                 "properties": {"done": {"type": "boolean"}, "tests_pass": {"type": "boolean"},
                                "summary": {"type": "string"}}}
REVIEW_SCHEMA = {"type": "object", "additionalProperties": False,
                 "required": ["verdict", "confidence", "reason"],
                 "properties": {"verdict": {"enum": ["correct", "incorrect"]},
                                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                                "reason": {"type": "string"}}}
REVIEW_TOOLS = ("Bash", "Read")  # no Edit; Bash could still write, which the tamper check catches


@dataclass(frozen=True)
class Call:
    mode: str  # repair | review
    model: str
    cap_usd: float


PLAN = (
    Call("repair", "claude-haiku-5-5", 0.10),
    Call("repair", "claude-sonnet-5-5", 0.35),
    Call("repair", "claude-sonnet-5-5", 0.35),
    Call("review", "claude-sonnet-5-5", 0.25),
    Call("repair", "claude-opus-5-5", 0.60),
)


def config_for(call: Call) -> claude_cli.AgentConfig:
    tools = REVIEW_TOOLS if call.mode == "review" else claude_cli.AgentConfig.tools
    return claude_cli.AgentConfig(model=call.model, max_turns=30, max_budget_usd=call.cap_usd,
                                  tools=tools, effort=EFFORT, wall_seconds=900)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="no model calls: offline agent run only")
    args = parser.parse_args(argv)
    assert sum(c.cap_usd for c in PLAN) <= TOTAL_CAP_USD, "per-call caps exceed the total cap"

    pin = integrity.load_pin(PROJECT_ROOT, "quixbugs")
    integrity.check(pin)
    secrets = {} if args.dry_run else claude_cli.load_secrets(PROJECT_ROOT / ".env")
    run_id = new_run_id() + ("-dry" if args.dry_run else "")
    raw_dir = RESULTS / "raw" / run_id
    log = RunLog(RESULTS / f"{run_id}.jsonl", run_id)
    log.write("run_start", experiment="E0-calibration", dry_run=args.dry_run,
              task=f"quixbugs/{PROGRAM}", effort=EFFORT, total_cap_usd=TOTAL_CAP_USD,
              plan=[asdict(c) for c in PLAN], prompts={"repair": REPAIR_PROMPT, "review": REVIEW_PROMPT},
              prices={"as_of": pricing.PRICES_AS_OF, **{k: asdict(v) for k, v in pricing.PRICES.items()}},
              benchmark={"name": pin.name, "commit": pin.commit}, cli_version=claude_cli.CLI_VERSION,
              versions=versions(PROJECT_ROOT, [claude_cli.IMAGE, l1.IMAGE]))

    spent, started = 0.0, time.monotonic()
    for index, call in enumerate(PLAN):
        if spent + call.cap_usd > TOTAL_CAP_USD:
            log.write("call_skipped", index=index, reason="total cap", spent_usd=round(spent, 4))
            continue
        ws = workspace.build_quixbugs(pin.path, PROGRAM, raw_dir / f"call{index}")
        prompt = (REPAIR_PROMPT if call.mode == "repair" else REVIEW_PROMPT).format(p=PROGRAM)
        schema = REPAIR_SCHEMA if call.mode == "repair" else REVIEW_SCHEMA
        cfg = config_for(call)
        result = claude_cli.run(ws.root, prompt, cfg, secrets, schema, network=not args.dry_run)
        granted = set(result.session.get("tools") or []) - {"StructuredOutput"}
        (raw_dir / f"call{index}.stream.jsonl").write_text(result.transcript)
        own_usd, unpriced = pricing.estimate(result.model_usage)
        spent += max(result.cost_usd, own_usd)
        sandbox_result, cases = l1.run_tests(ws.root, ws.test_file, raw_dir / f"call{index}-l1")
        fields = {k: v for k, v in asdict(result).items() if k not in ("raw", "transcript")}
        log.write("agent_call", index=index, **asdict(call), agent=fields, own_estimate_usd=round(own_usd, 5),
                  unpriced_models=unpriced, tampered=workspace.tampered(ws),
                  tools_as_requested=granted == set(cfg.tools),
                  l1={o: sum(c.outcome == o for c in cases) for o in ("passed", "failed", "error", "timeout")},
                  l1_exit=sandbox_result.exit_code, spent_usd=round(spent, 4))
        print(f"call{index} {call.mode:6} {call.model:18} ok={result.ok} reason={result.terminal_reason} "
              f"cli=${result.cost_usd:.4f} own=${own_usd:.4f} turns={result.num_turns} "
              f"l1_pass={sum(c.outcome == 'passed' for c in cases)}/{len(cases)} "
              f"claim={result.structured_output}", flush=True)
        if not args.dry_run and result.terminal_reason == "api_error":
            # Auth, billing (credit used up) or network: stop, never count it as an agent failure.
            log.write("run_stopped", reason="api_error", detail=result.text[:500])
            break

    log.write("run_end", seconds=round(time.monotonic() - started, 1), spent_usd=round(spent, 4))
    log.close()
    print(f"\nrun {run_id}: spent ~${spent:.4f} -> {log.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
