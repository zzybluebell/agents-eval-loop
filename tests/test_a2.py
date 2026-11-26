import json
from pathlib import Path

from harness import a2


def _record(cid, program, **status):
    return {"kind": "candidate", "role": "mutant", "candidate_id": cid, "program": program,
            "operator": "op", "line": 1, "status": status}


def test_qualifying_needs_original_tests_passing_and_a_differential_kill(tmp_path: Path):
    log = tmp_path / "e1.jsonl"
    rows = [
        {"kind": "run_start"},
        _record("p-m000", "p", l1="survived", **{"l2b@1": "killed"}),             # A2
        _record("p-m001", "p", l1="killed", **{"l2b@1": "killed"}),               # original tests catch it
        _record("p-m002", "p", l1="survived", **{"l2b@1": "survived"}, heavy="killed"),  # A2 via heavy
        _record("p-m003", "p", l1="survived", **{"l2a@1": "killed", "l2b@1": "survived"}),  # no differential kill
    ]
    log.write_text("\n".join(json.dumps(r) for r in rows))
    found = a2.qualifying(log)
    assert [r["candidate_id"] for r in found] == ["p-m000", "p-m002"]
    assert a2._killing_run(found[0]) == {"seed": 1, "max_examples": 200}
    assert a2._killing_run(found[1]) == {"seed": 99, "max_examples": 2000}


def test_select_caps_per_program_only_when_over_target():
    found = [_record(f"{p}-m{i:03d}", p) for p in "ab" for i in range(5)]
    assert len(a2.select(found, target=20, per_program=2)) == 10
    picked = a2.select(found, target=4, per_program=2)
    assert len(picked) == 4 and picked == a2.select(found, target=4, per_program=2)
