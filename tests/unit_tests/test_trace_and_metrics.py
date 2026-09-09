from __future__ import annotations

import json
import tempfile
import textwrap
import unittest
from pathlib import Path

from mlops.metrics_evaluator import evaluate_paths, format_markdown
from mlops.trace_logger import TraceLogger
from tools.dynamic_tracer import trace_python_script


class TraceAndMetricsTests(unittest.TestCase):
    def test_trace_logger_writes_and_summarizes_events(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = TraceLogger(Path(temp_dir) / "trace.jsonl")
            logger.log_event("ast_parser", "example.py", "passed", findings_count=0)
            logger.log_event("cpp_static_analyzer", "sample.cpp", "warning", findings_count=2)
            summary = logger.summarize()
            self.assertEqual(summary["event_count"], 2)
            self.assertEqual(summary["findings_total"], 2)
            self.assertEqual(summary["tool_counts"]["ast_parser"], 1)

    def test_metrics_evaluator_aggregates_json_and_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            json_report = temp_path / "report.json"
            jsonl_report = temp_path / "trace.jsonl"
            json_report.write_text(
                json.dumps(
                    {
                        "findings": [
                            {"severity": "high", "message": "issue"},
                            {"severity": "low", "message": "note"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            jsonl_report.write_text(
                json.dumps({"tool": "ast_parser", "status": "passed", "findings_count": 0}) + "\n",
                encoding="utf-8",
            )
            summary = evaluate_paths([json_report, jsonl_report])
            self.assertEqual(summary["input_count"], 2)
            self.assertEqual(summary["total_findings"], 2)
            self.assertEqual(summary["severity_counts"]["high"], 1)
            self.assertEqual(summary["error_count"], 0)
            self.assertIn("Passed gate", format_markdown(summary))

    def test_metrics_evaluator_fails_closed_for_empty_inputs(self) -> None:
        summary = evaluate_paths([])
        self.assertEqual(summary["input_count"], 0)
        self.assertFalse(summary["passed"])

    def test_metrics_evaluator_fails_for_explicit_report_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "parse-report.json"
            report_path.write_text(
                json.dumps({"errors": ["invalid syntax"], "findings": []}),
                encoding="utf-8",
            )
            summary = evaluate_paths([report_path])
            self.assertEqual(summary["error_count"], 1)
            self.assertFalse(summary["passed"])

    def test_dynamic_tracer_executes_python_script(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            script_path = Path(temp_dir) / "sample_script.py"
            script_path.write_text(
                textwrap.dedent(
                    """
                    def main():
                        value = 1 + 1
                        print(value)

                    if __name__ == \"__main__\":
                        main()
                    """
                ),
                encoding="utf-8",
            )
            summary = trace_python_script(script_path)
            self.assertEqual(summary.return_code, 0)
            self.assertIn(str(script_path), summary.executed_files)


if __name__ == "__main__":
    unittest.main()
