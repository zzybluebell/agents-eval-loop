import pytest

from verifier import dafny


@pytest.mark.parametrize("exit_code,summarised,errors,timeouts,want", [
    (0, True, 0, 0, "verified"),
    (4, True, 1, 0, "not_proved"),
    (4, True, 0, 1, "timeout"),
    (2, True, 0, 0, "warnings"),     # e.g. an assume without {:axiom}
    (2, False, 0, 0, "tool_error"),  # parse / resolution error, nothing verified
    (None, False, 0, 0, "timeout"),  # sandbox wall clock
])
def test_status(exit_code, summarised, errors, timeouts, want):
    assert dafny._status(exit_code, summarised, errors, timeouts) == want


def test_summary_regex_matches_real_output():
    assert dafny._SUMMARY.search("Dafny program verifier finished with 0 verified, 1 error").groups() == ("0", "1", None)
    assert dafny._SUMMARY.search("finished with 1 verified, 0 errors, 2 time outs").groups() == ("1", "0", "2")
    assert dafny._AUDIT.search("Dafny auditor completed with 1 findings").group(1) == "1"
