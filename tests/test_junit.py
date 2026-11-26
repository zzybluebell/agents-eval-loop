from pathlib import Path

from harness import junit

XML = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" tests="5">
  <testcase classname="python_testcases.test_x" name="test_x[a]" time="0.001"/>
  <testcase classname="python_testcases.test_x" name="test_x[b]" time="0.002">
    <failure message="assert 1 == 2">details</failure></testcase>
  <testcase classname="python_testcases.test_x" name="test_x[c]" time="2.004">
    <failure message="Failed: Timeout (&gt;2.0s) from pytest-timeout.">stack</failure></testcase>
  <testcase classname="python_testcases.test_x" name="test_x[d]" time="0.0">
    <skipped type="pytest.skip" message="slow">skip</skipped></testcase>
  <testcase classname="" name="python_testcases.test_y" time="0.0">
    <error message="collection failure">SyntaxError</error></testcase>
</testsuite></testsuites>
"""


def test_parse_classifies_every_outcome(tmp_path: Path):
    path = tmp_path / "r.xml"
    path.write_text(XML)
    cases = junit.parse(path)
    assert [c.outcome for c in cases] == ["passed", "failed", "timeout", "skipped", "error"]
    assert cases[0].test_id == "python_testcases.test_x::test_x[a]"
    assert cases[4].test_id == "python_testcases.test_y"
    assert cases[2].seconds == 2.004
    assert cases[1].message == "assert 1 == 2"


def test_long_messages_are_truncated(tmp_path: Path):
    path = tmp_path / "r.xml"
    path.write_text(XML.replace("assert 1 == 2", "x" * 1000))
    assert len(junit.parse(path)[1].message) == 300
