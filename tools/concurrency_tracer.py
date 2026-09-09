"""Concurrency-risk heuristics for C++ review qualification."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(slots=True)
class ConcurrencyIssue:
    """Potential threading issue."""

    severity: str
    message: str
    line: int | None = None
    rule_id: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "severity": self.severity,
            "message": self.message,
            "line": self.line,
            "rule_id": self.rule_id,
        }


@dataclass(slots=True)
class ConcurrencyReport:
    """Serializable threading analysis report."""

    path: str
    issues: list[ConcurrencyIssue] = field(default_factory=list)
    counters: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "issues": [issue.to_dict() for issue in self.issues],
            "counters": self.counters,
        }


THREAD_PATTERN = re.compile(r"\bstd::(?:thread|async)\b")
SYNC_PATTERN = re.compile(r"\bstd::(?:mutex|lock_guard|scoped_lock|unique_lock|atomic|condition_variable)\b")


def analyze_concurrency_in_source(source: str, path: str = "<memory>") -> ConcurrencyReport:
    """Perform conservative concurrency checks."""

    issues: list[ConcurrencyIssue] = []
    counters = {
        "thread_tokens": len(THREAD_PATTERN.findall(source)),
        "detach_calls": len(re.findall(r"\.detach\s*\(", source)),
        "join_calls": len(re.findall(r"\.join\s*\(", source)),
        "sync_tokens": len(SYNC_PATTERN.findall(source)),
    }
    for line_number, line in enumerate(source.splitlines(), start=1):
        if ".detach(" in line:
            issues.append(ConcurrencyIssue("high", "Detached thread detected; verify object lifetime and shutdown semantics.", line_number, "CON001"))
        if "volatile" in line:
            issues.append(ConcurrencyIssue("medium", "`volatile` is not a synchronization primitive; prefer atomics or locks.", line_number, "CON002"))
    if counters["thread_tokens"] and not counters["join_calls"]:
        issues.append(ConcurrencyIssue("medium", "Thread usage detected without an obvious join call.", rule_id="CON003"))
    if counters["thread_tokens"] and not counters["sync_tokens"]:
        issues.append(ConcurrencyIssue("medium", "Thread usage detected without visible synchronization primitives.", rule_id="CON004"))
    return ConcurrencyReport(path=path, issues=issues, counters=counters)


def analyze_concurrency(paths: Iterable[str | Path]) -> list[ConcurrencyReport]:
    """Analyze multiple source files from disk."""

    reports: list[ConcurrencyReport] = []
    for path in paths:
        file_path = Path(path)
        reports.append(analyze_concurrency_in_source(file_path.read_text(encoding="utf-8"), path=str(file_path)))
    return reports


def main() -> int:
    parser = argparse.ArgumentParser(description="Run heuristic concurrency checks on C/C++ files")
    parser.add_argument("paths", nargs="+", help="Files to inspect")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args()

    json.dump([report.to_dict() for report in analyze_concurrency(args.paths)], fp=__import__("sys").stdout, indent=2 if args.pretty else None)
    __import__("sys").stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
