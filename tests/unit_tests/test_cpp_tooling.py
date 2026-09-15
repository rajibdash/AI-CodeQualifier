from __future__ import annotations

import unittest

from mlops.cpp_metrics_collector import collect_metrics_from_source
from tools.concurrency_tracer import analyze_concurrency_in_source
from tools.cpp_static_analyzer import analyze_cpp_source
from tools.memory_safety_checker import check_memory_safety_in_source

CPP_SAMPLE = """
#include <thread>
#include <cstring>
using namespace std;

class Worker {};

int main() {
    char buffer[8];
    strcpy(buffer, \"unsafe\");
    std::thread t([] {});
    t.detach();
    return 0;
}
"""


class CppToolingTests(unittest.TestCase):
    def test_static_analyzer_reports_unsafe_apis(self) -> None:
        report = analyze_cpp_source(CPP_SAMPLE)
        rule_ids = {finding.rule_id for finding in report.findings}
        self.assertIn("CPP001", rule_ids)
        self.assertIn("CPP004", rule_ids)

    def test_memory_checker_reports_buffer_risks(self) -> None:
        report = check_memory_safety_in_source(CPP_SAMPLE)
        issue_ids = {issue.rule_id for issue in report.issues}
        self.assertIn("MEM001", issue_ids)
        self.assertIn("MEM003", issue_ids)

    def test_concurrency_tracer_reports_detached_thread(self) -> None:
        report = analyze_concurrency_in_source(CPP_SAMPLE)
        issue_ids = {issue.rule_id for issue in report.issues}
        self.assertIn("CON001", issue_ids)

    def test_cpp_metrics_collector_counts_structural_elements(self) -> None:
        metrics = collect_metrics_from_source(CPP_SAMPLE)
        self.assertGreaterEqual(metrics.function_count, 1)
        self.assertGreaterEqual(metrics.class_count, 1)
        self.assertGreaterEqual(metrics.include_count, 1)


if __name__ == "__main__":
    unittest.main()
