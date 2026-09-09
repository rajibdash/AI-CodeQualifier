"""Memory-safety heuristics for review-time C/C++ qualification."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(slots=True)
class MemoryIssue:
    """Potential memory-safety issue."""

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
class MemorySafetyReport:
    """Serializable output for memory checks."""

    path: str
    issues: list[MemoryIssue] = field(default_factory=list)
    counters: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "issues": [issue.to_dict() for issue in self.issues],
            "counters": self.counters,
        }


UNSAFE_APIS = re.compile(r"\b(strcpy|strcat|sprintf|vsprintf|gets)\s*\(")
RAW_POINTER = re.compile(r"\b(?:char|int|float|double|bool|\w+(?:::\w+)*)\s*\*\s*[A-Za-z_]\w*")
STACK_ARRAY = re.compile(r"\bchar\s+[A-Za-z_]\w*\s*\[[^\]]+\]")


def check_memory_safety_in_source(source: str, path: str = "<memory>") -> MemorySafetyReport:
    """Inspect source text for memory-risk patterns."""

    issues: list[MemoryIssue] = []
    counters = {
        "raw_new": len(re.findall(r"\bnew\b", source)),
        "raw_delete": len(re.findall(r"\bdelete\b", source)),
        "malloc": len(re.findall(r"\bmalloc\s*\(", source)),
        "free": len(re.findall(r"\bfree\s*\(", source)),
    }
    for line_number, line in enumerate(source.splitlines(), start=1):
        if UNSAFE_APIS.search(line):
            issues.append(MemoryIssue("high", "Unsafe C string API detected.", line_number, "MEM001"))
        if RAW_POINTER.search(line) and "const" not in line:
            issues.append(MemoryIssue("medium", "Raw pointer declaration detected; verify ownership semantics.", line_number, "MEM002"))
        if STACK_ARRAY.search(line):
            issues.append(MemoryIssue("medium", "Fixed-size character buffer detected; check bounds handling.", line_number, "MEM003"))
    if counters["raw_new"] > counters["raw_delete"]:
        issues.append(MemoryIssue("medium", "More `new` than `delete` tokens detected; review for leaks.", rule_id="MEM004"))
    if counters["malloc"] > counters["free"]:
        issues.append(MemoryIssue("medium", "More `malloc` than `free` tokens detected; review for leaks.", rule_id="MEM005"))
    return MemorySafetyReport(path=path, issues=issues, counters=counters)


def check_memory_safety(paths: Iterable[str | Path]) -> list[MemorySafetyReport]:
    """Check one or more files from disk."""

    reports: list[MemorySafetyReport] = []
    for path in paths:
        file_path = Path(path)
        reports.append(check_memory_safety_in_source(file_path.read_text(encoding="utf-8"), path=str(file_path)))
    return reports


def main() -> int:
    parser = argparse.ArgumentParser(description="Run heuristic memory-safety checks on C/C++ files")
    parser.add_argument("paths", nargs="+", help="Files to inspect")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args()

    json.dump([report.to_dict() for report in check_memory_safety(args.paths)], fp=__import__("sys").stdout, indent=2 if args.pretty else None)
    __import__("sys").stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
