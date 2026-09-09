"""Collect lightweight C/C++ quality metrics for CodeQualifier."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.ast_parser import parse_source, walk_nodes  # noqa: E402


@dataclass(slots=True)
class CppMetrics:
    """Serializable file metrics."""

    path: str
    line_count: int
    non_empty_lines: int
    comment_lines: int
    function_count: int
    class_count: int
    include_count: int
    estimated_cyclomatic_complexity: int

    def to_dict(self) -> dict[str, int | str]:
        return {
            "path": self.path,
            "line_count": self.line_count,
            "non_empty_lines": self.non_empty_lines,
            "comment_lines": self.comment_lines,
            "function_count": self.function_count,
            "class_count": self.class_count,
            "include_count": self.include_count,
            "estimated_cyclomatic_complexity": self.estimated_cyclomatic_complexity,
        }


def collect_metrics_from_source(source: str, path: str = "<memory>", language: str = "cpp") -> CppMetrics:
    """Collect simple C/C++ metrics without external toolchains."""

    lines = source.splitlines()
    parse_result = parse_source(source, language=language, path=path)
    nodes = list(walk_nodes(parse_result.root))
    complexity = 1 + len(re.findall(r"\b(if|for|while|case|catch)\b|&&|\|\|", source))
    return CppMetrics(
        path=path,
        line_count=len(lines),
        non_empty_lines=sum(1 for line in lines if line.strip()),
        comment_lines=sum(1 for line in lines if line.strip().startswith(("//", "/*", "*"))),
        function_count=sum(node.kind == "function" for node in nodes),
        class_count=sum(node.kind == "class" for node in nodes),
        include_count=sum(node.kind == "include" for node in nodes),
        estimated_cyclomatic_complexity=complexity,
    )


def collect_metrics(path: str | Path) -> CppMetrics:
    """Collect metrics from a source file."""

    file_path = Path(path)
    language = "c" if file_path.suffix.lower() == ".c" else "cpp"
    return collect_metrics_from_source(file_path.read_text(encoding="utf-8"), path=str(file_path), language=language)


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect lightweight C/C++ metrics")
    parser.add_argument("paths", nargs="+", help="Source files to inspect")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args()

    payload = [collect_metrics(path).to_dict() for path in args.paths]
    json.dump(payload, sys.stdout, indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
