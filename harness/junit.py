"""Turn pytest's JUnit XML into one record per test case."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

OUTCOMES = ("passed", "failed", "error", "skipped", "timeout")
_MESSAGE_LIMIT = 300
# pytest-timeout 2.4 fails a test with "Failed: Timeout (>10.0s) from pytest-timeout."
_TIMEOUT_MARK = "Timeout ("


@dataclass(frozen=True)
class CaseResult:
    test_id: str
    outcome: str
    seconds: float
    message: str


def parse(path: Path) -> list[CaseResult]:
    root = ET.parse(path).getroot()
    return [_case(node) for node in root.iter("testcase")]


def _case(node: ET.Element) -> CaseResult:
    test_id = "::".join(part for part in (node.get("classname"), node.get("name")) if part)
    seconds = float(node.get("time") or 0.0)
    for tag in ("failure", "error", "skipped"):
        child = node.find(tag)
        if child is not None:
            message = (child.get("message") or child.text or "").strip()
            return CaseResult(test_id, _outcome(tag, message), seconds, message[:_MESSAGE_LIMIT])
    return CaseResult(test_id, "passed", seconds, "")


def _outcome(tag: str, message: str) -> str:
    if tag == "skipped":
        return "skipped"
    if _TIMEOUT_MARK in message and "pytest-timeout" in message:
        return "timeout"
    return "failed" if tag == "failure" else "error"
