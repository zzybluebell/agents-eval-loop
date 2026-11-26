from collections import Counter
from pathlib import Path

import pytest

from harness import baseline, integrity, quixbugs

ROOT = Path(__file__).resolve().parent.parent


def test_pinned_checkout_is_untouched():
    integrity.check(integrity.load_pin(ROOT, "quixbugs"))


def test_wrong_pin_is_refused():
    pin = integrity.load_pin(ROOT, "quixbugs")
    with pytest.raises(integrity.IntegrityError, match="pinned"):
        integrity.check(integrity.Pin(pin.name, pin.path, pin.url, "0" * 40))


def test_forty_programs():
    names = quixbugs.programs(ROOT / "benchmarks" / "quixbugs")
    assert len(names) == 40 and "quicksort" in names and "node" not in names


def test_correct_flag_only_for_correct_variant():
    buggy = quixbugs.sandbox_command("gcd", "buggy", 10, "gcd.buggy.xml")
    correct = quixbugs.sandbox_command("gcd", "correct", 10, "gcd.correct.xml")
    assert "--correct" not in buggy and correct[-1] == "--correct"
    assert "python_testcases/test_gcd.py" in buggy and "--timeout=10" in buggy
    with pytest.raises(ValueError):
        quixbugs.sandbox_command("gcd", "fixed", 10, "x.xml")


@pytest.mark.parametrize("variant,counts,ran,want", [
    ("correct", Counter(passed=5), True, "ok"),
    ("correct", Counter(passed=4, timeout=1), True, "correct_version_fails"),
    ("buggy", Counter(passed=4, failed=1), True, "ok"),
    ("buggy", Counter(passed=5, skipped=1), True, "bug_not_detected"),
    ("buggy", Counter(), False, "sandbox_error"),
])
def test_expectation(variant, counts, ran, want):
    assert baseline.expectation(variant, counts, ran) == want
