from pathlib import Path

from harness import candidates

L2_XML = """<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest">
  <testcase classname="ael_tests.test_l2a_gcd" name="test_properties" time="0.5"/>
  <testcase classname="ael_tests.test_l2b_gcd" name="test_differential" time="0.5">
    <failure message="AssertionError: candidate 3 != reference 1">x</failure></testcase>
</testsuite></testsuites>"""
COLLECTION_XML = """<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest">
  <testcase classname="" name="ael_tests.test_l2a_gcd" time="0"><error message="collection failure">e</error></testcase>
  <testcase classname="" name="ael_tests.test_l2b_gcd" time="0"><error message="collection failure">e</error></testcase>
</testsuite></testsuites>"""


def _status(tmp_path: Path, exit_code, xml_text, mark):
    xml = tmp_path / "r.xml"
    if xml_text is not None:
        xml.write_text(xml_text)
    record = {"id": "c", "run": "l2@1", "exit": exit_code, "seconds": 1.0, "tail": "tail"}
    return candidates._result(record, "x", xml, mark).status


def test_shared_l2_run_is_split_per_file(tmp_path: Path):
    assert _status(tmp_path, 1, L2_XML, "test_l2a_") == "survived"
    assert _status(tmp_path, 1, L2_XML, "test_l2b_") == "killed"


def test_import_failure_kills_both_files(tmp_path: Path):
    assert _status(tmp_path, 2, COLLECTION_XML, "test_l2a_") == "killed"
    assert _status(tmp_path, 2, COLLECTION_XML, "test_l2b_") == "killed"


def test_wall_clock_kills_and_harness_errors_are_not_kills(tmp_path: Path):
    assert _status(tmp_path, None, None, "test_l2a_") == "killed"
    assert _status(tmp_path, 4, None, "") == "tool_error"
    assert _status(tmp_path, 0, None, "") == "survived"
