"""Runtime tracer for Python entry points used in CodeQualifier validation."""

from __future__ import annotations

import argparse
import json
import runpy
import sys
import trace
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class TraceSummary:
    """Captured execution summary for one Python script."""

    script: str
    argv: list[str]
    return_code: int
    executed_files: list[str]
    line_counts: dict[str, int]
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "script": self.script,
            "argv": self.argv,
            "return_code": self.return_code,
            "executed_files": self.executed_files,
            "line_counts": self.line_counts,
            "error": self.error,
        }


def trace_python_script(script_path: str | Path, argv: list[str] | None = None) -> TraceSummary:
    """Trace a Python script with the standard-library trace module."""

    file_path = Path(script_path).resolve()
    arguments = list(argv or [])
    tracer = trace.Trace(count=True, trace=False)
    original_argv = sys.argv[:]
    return_code = 0
    error: str | None = None
    try:
        sys.argv = [str(file_path), *arguments]
        tracer.runctx(
            "runpy.run_path(script, run_name='__main__')",
            {"runpy": runpy, "script": str(file_path)},
            {},
        )
    except SystemExit as exc:
        return_code = exc.code if isinstance(exc.code, int) else 1
    except Exception as exc:  # pragma: no cover - defensive CLI behavior
        return_code = 1
        error = str(exc)
    finally:
        sys.argv = original_argv
    results = tracer.results().counts
    line_counts: dict[str, int] = {}
    script_root = str(file_path.parent)
    for (filename, _line_number), count in results.items():
        if filename.startswith(script_root):
            line_counts[filename] = line_counts.get(filename, 0) + count
    executed_files = sorted(line_counts)
    return TraceSummary(
        script=str(file_path),
        argv=arguments,
        return_code=return_code,
        executed_files=executed_files,
        line_counts=line_counts,
        error=error,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Trace a Python script and emit JSON metrics")
    parser.add_argument("script", help="Python script to execute")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="Arguments passed to the script")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args()

    summary = trace_python_script(args.script, argv=args.args)
    json.dump(summary.to_dict(), sys.stdout, indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return summary.return_code


if __name__ == "__main__":
    raise SystemExit(main())
