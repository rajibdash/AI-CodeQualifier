"""Heuristic C/C++ static checks for the CodeQualifier MVP."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.ast_parser import parse_source, walk_nodes  # noqa: E402


@dataclass(slots=True)
class Finding:
    """Single analyzer finding."""

    severity: str
    category: str
    message: str
    line: int | None = None
    rule_id: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "severity": self.severity,
            "category": self.category,
            "message": self.message,
            "line": self.line,
            "rule_id": self.rule_id,
        }


@dataclass(slots=True)
class AnalysisReport:
    """Serializable report for one source file."""

    path: str
    language: str
    findings: list[Finding] = field(default_factory=list)
    metrics: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "language": self.language,
            "findings": [finding.to_dict() for finding in self.findings],
            "metrics": self.metrics,
        }


RULES: list[tuple[re.Pattern[str], str, str, str, str]] = [
    (re.compile(r"\busing\s+namespace\s+std\s*;"), "low", "style", "Prefer explicit namespace qualification in review-critical code.", "CPP001"),
    (re.compile(r"\bnew\b"), "medium", "memory", "Raw `new` detected; prefer RAII containers or smart pointers.", "CPP002"),
    (re.compile(r"\bmalloc\s*\("), "high", "memory", "Manual heap allocation detected; validate ownership and failure handling.", "CPP003"),
    (re.compile(r"\b(strcpy|strcat|sprintf|vsprintf|gets)\s*\("), "high", "unsafe-api", "Unsafe C string API detected.", "CPP004"),
    (re.compile(r"\bcatch\s*\(\s*[A-Za-z_:][\w:<>]*\s+[A-Za-z_]\w*\s*\)"), "medium", "exceptions", "Exception appears to be caught by value; prefer `const&`.", "CPP005"),
    (re.compile(r"\bNULL\b"), "low", "modernization", "Prefer `nullptr` in modern C++ code.", "CPP006"),
]


def analyze_cpp_source(source: str, path: str = "<memory>", language: str = "cpp") -> AnalysisReport:
    """Analyze C/C++ source code with conservative heuristics."""

    parse_result = parse_source(source, language=language, path=path)
    findings: list[Finding] = []
    for line_number, line in enumerate(source.splitlines(), start=1):
        for pattern, severity, category, message, rule_id in RULES:
            if pattern.search(line):
                findings.append(Finding(severity=severity, category=category, message=message, line=line_number, rule_id=rule_id))
    nodes = list(walk_nodes(parse_result.root))
    metrics = {
        "line_count": len(source.splitlines()),
        "node_count": len(nodes),
        "function_count": sum(node.kind == "function" for node in nodes),
        "class_count": sum(node.kind == "class" for node in nodes),
        "finding_count": len(findings),
    }
    return AnalysisReport(path=path, language=parse_result.language, findings=findings, metrics=metrics)


def analyze_cpp_file(path: str | Path) -> AnalysisReport:
    """Analyze a source file from disk."""

    file_path = Path(path)
    language = "c" if file_path.suffix.lower() == ".c" else "cpp"
    return analyze_cpp_source(file_path.read_text(encoding="utf-8"), path=str(file_path), language=language)


def analyze_many(paths: Iterable[str | Path]) -> list[AnalysisReport]:
    """Analyze multiple files."""

    return [analyze_cpp_file(path) for path in paths]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run heuristic CodeQualifier C/C++ checks")
    parser.add_argument("paths", nargs="+", help="C/C++ source files to analyze")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args()

    reports = [report.to_dict() for report in analyze_many(args.paths)]
    json.dump(reports, sys.stdout, indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
