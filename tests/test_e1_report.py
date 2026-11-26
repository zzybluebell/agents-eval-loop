import pytest

from harness import e1_report


def _mutant(**status):
    return {"role": "mutant", "status": status}


def test_classify():
    assert e1_report.classify(_mutant(l1="killed", heavy="survived")) == "killed_by_something"
    assert e1_report.classify(_mutant(l1="survived", heavy="survived")) == "suspected_equivalent"
    assert e1_report.classify(_mutant(l1="tool_error", heavy="killed")) == "tool_error"


def test_scores_exclude_equivalents_and_combine_checks_per_seed():
    mutants = [
        _mutant(l1v="killed", l1="killed", **{"l2a@1": "survived", "l2b@1": "survived",
                                              "l2a@2": "survived", "l2b@2": "survived"}),
        _mutant(l1v="survived", l1="survived", **{"l2a@1": "killed", "l2b@1": "killed",
                                                  "l2a@2": "survived", "l2b@2": "killed"}),
        _mutant(l1v="survived", l1="survived", **{"l2a@1": "survived", "l2b@1": "survived",
                                                  "l2a@2": "survived", "l2b@2": "survived"}, heavy="survived"),
    ]
    scores = e1_report.scores(mutants, [1, 2])
    assert scores["L1v"] == [0.5, 0.5]
    assert scores["L2a"] == [0.5, 0.0]
    assert scores["L1v+L2a"] == [1.0, 0.5]
    assert scores["L1v+L2a+L2b"] == [1.0, 1.0]


@pytest.mark.parametrize("values,text", [([0.5, 0.5], "50.0%"), ([0.4, 0.6], "50.0% [40.0%-60.0%]"), ([], "-")])
def test_fmt(values, text):
    assert e1_report.fmt(values) == text
