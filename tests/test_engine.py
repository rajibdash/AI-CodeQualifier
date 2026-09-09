"""Tests for the qualification engine and CLI behaviour."""

from __future__ import annotations

import contextlib
import io
import itertools
import json
import unittest

from ai_codequalifier.cli import main
from ai_codequalifier.engine import QualifierConfig, QualifierEngine
from ai_codequalifier.models import QualificationRequest


class QualifierEngineTests(unittest.TestCase):
    """Exercise supported qualification combinations and validation paths."""

    def test_all_check_combinations(self) -> None:
        combinations = itertools.product((False, True), repeat=4)

        for tests_passed, score_ok, security_ok, approvals_ok in combinations:
            with self.subTest(
                tests_passed=tests_passed,
                score_ok=score_ok,
                security_ok=security_ok,
                approvals_ok=approvals_ok,
            ):
                request = QualificationRequest(
                    change_id="I-demo",
                    automated_tests_passed=tests_passed,
                    policy_score=80 if score_ok else 79,
                    security_findings=0 if security_ok else 1,
                    required_reviewers=1,
                    approvals=1 if approvals_ok else 0,
                )

                report = QualifierEngine(QualifierConfig(min_policy_score=80)).evaluate(request)

                self.assertEqual(report.approved, all((tests_passed, score_ok, security_ok, approvals_ok)))
                self.assertEqual(len(report.results), 4)

                expected_failed = {
                    "automated_tests": not tests_passed,
                    "policy_score": not score_ok,
                    "security_findings": not security_ok,
                    "reviewer_approvals": not approvals_ok,
                }
                self.assertEqual(
                    sorted(report.failed_checks),
                    sorted(name for name, failed in expected_failed.items() if failed),
                )

    def test_invalid_request_values_raise_value_error(self) -> None:
        invalid_inputs = (
            {"change_id": "", "automated_tests_passed": True, "policy_score": 80, "security_findings": 0, "required_reviewers": 1, "approvals": 1},
            {"change_id": "I-demo", "automated_tests_passed": True, "policy_score": 101, "security_findings": 0, "required_reviewers": 1, "approvals": 1},
            {"change_id": "I-demo", "automated_tests_passed": True, "policy_score": 80, "security_findings": -1, "required_reviewers": 1, "approvals": 1},
            {"change_id": "I-demo", "automated_tests_passed": True, "policy_score": 80, "security_findings": 0, "required_reviewers": -1, "approvals": 1},
            {"change_id": "I-demo", "automated_tests_passed": True, "policy_score": 80, "security_findings": 0, "required_reviewers": 1, "approvals": -1},
        )

        for payload in invalid_inputs:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    QualificationRequest(**payload)


class CliTests(unittest.TestCase):
    """Validate CLI exit codes, output, and error handling."""

    def run_cli(self, *arguments: str) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = main(arguments)
        return exit_code, stdout.getvalue(), stderr.getvalue()

    def test_cli_returns_zero_for_approved_change(self) -> None:
        exit_code, stdout, stderr = self.run_cli(
            "--change-id",
            "I123456",
            "--tests-passed",
            "--policy-score",
            "90",
            "--security-findings",
            "0",
            "--required-reviewers",
            "2",
            "--approvals",
            "2",
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        payload = json.loads(stdout)
        self.assertTrue(payload["approved"])
        self.assertEqual(payload["failed_checks"], [])

    def test_cli_returns_one_for_rejected_change(self) -> None:
        exit_code, stdout, _ = self.run_cli(
            "--change-id",
            "I123456",
            "--tests-failed",
            "--policy-score",
            "70",
            "--security-findings",
            "1",
            "--required-reviewers",
            "2",
            "--approvals",
            "0",
        )

        self.assertEqual(exit_code, 1)
        payload = json.loads(stdout)
        self.assertFalse(payload["approved"])
        self.assertEqual(
            sorted(payload["failed_checks"]),
            ["automated_tests", "policy_score", "reviewer_approvals", "security_findings"],
        )

    def test_cli_returns_two_for_invalid_input(self) -> None:
        exit_code, stdout, stderr = self.run_cli(
            "--change-id",
            "I123456",
            "--tests-passed",
            "--policy-score",
            "120",
        )

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("Invalid qualification input", stderr)
