"""Aggregate CodeQualifier analysis outputs into simple validation metrics."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SEVERITY_LEVELS = ("critical", "high", "medium", "low", "info")


def evaluate_paths(paths: list[str | Path]) -> dict[str, Any]:
    """Aggregate JSON and JSONL analyzer outputs."""

    severity_counts = {level: 0 for level in SEVERITY_LEVELS}
    status_counts: dict[str, int] = {}
    tools: dict[str, int] = {}
    total_findings = 0
    processed_paths = 0
    error_count = 0

    for path in paths:
        file_path = Path(path)
        processed_paths += 1
        if file_path.suffix == ".jsonl":
            for line in file_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                event = json.loads(line)
                status = str(event.get("status", "unknown"))
                tool = str(event.get("tool", "unknown"))
                status_counts[status] = status_counts.get(status, 0) + 1
                tools[tool] = tools.get(tool, 0) + 1
                total_findings += int(event.get("findings_count", 0))
            continue

        payload = json.loads(file_path.read_text(encoding="utf-8"))
        reports = payload if isinstance(payload, list) else [payload]
        for report in reports:
            error_count += _count_explicit_errors(report)
            for finding in report.get("findings", []):
                severity = str(finding.get("severity", "info")).lower()
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
                total_findings += 1
            if "issues" in report:
                for issue in report["issues"]:
                    severity = str(issue.get("severity", "info")).lower()
                    severity_counts[severity] = severity_counts.get(severity, 0) + 1
                    total_findings += 1
    passed = (
        processed_paths > 0
        and error_count == 0
        and severity_counts["critical"] == 0
        and severity_counts["high"] == 0
        and status_counts.get("failed", 0) == 0
    )
    return {
        "input_count": processed_paths,
        "total_findings": total_findings,
        "severity_counts": severity_counts,
        "status_counts": status_counts,
        "tools": tools,
        "error_count": error_count,
        "passed": passed,
    }


def _count_explicit_errors(report: dict[str, Any]) -> int:
    """Count hard errors reported by an analyzer payload."""

    total = 0
    errors = report.get("errors")
    if isinstance(errors, list):
        total += sum(1 for error in errors if error)
    elif errors:
        total += 1
    status = str(report.get("status", "")).lower()
    if status == "failed":
        total += 1
    return total


def format_markdown(summary: dict[str, Any]) -> str:
    """Render a small markdown summary."""

    severity_parts = ", ".join(f"{level}: {summary['severity_counts'].get(level, 0)}" for level in SEVERITY_LEVELS)
    status_parts = ", ".join(f"{name}: {count}" for name, count in sorted(summary["status_counts"].items())) or "none"
    tool_parts = ", ".join(f"{name}: {count}" for name, count in sorted(summary["tools"].items())) or "none"
    return "\n".join(
        [
            "# CodeQualifier Metrics",
            f"- Inputs processed: {summary['input_count']}",
            f"- Total findings: {summary['total_findings']}",
            f"- Explicit errors: {summary['error_count']}",
            f"- Severities: {severity_parts}",
            f"- Statuses: {status_parts}",
            f"- Tools: {tool_parts}",
            f"- Passed gate: {'yes' if summary['passed'] else 'no'}",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate CodeQualifier JSON/JSONL reports")
    parser.add_argument("paths", nargs="*", help="Report paths to aggregate")
    parser.add_argument("--output-format", choices=("json", "markdown"), default="json")
    args = parser.parse_args()

    summary = evaluate_paths(args.paths)
    if args.output_format == "markdown":
        sys.stdout.write(format_markdown(summary) + "\n")
    else:
        json.dump(summary, sys.stdout, indent=2)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
