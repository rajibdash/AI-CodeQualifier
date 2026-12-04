"""Command line interface for the qualification engine."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from typing import Sequence

from .engine import QualifierEngine
from .models import QualificationRequest

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Create the command line parser."""

    parser = argparse.ArgumentParser(
        prog="ai_codequalifier",
        description="Evaluate whether a change is ready for expert review.",
    )
    parser.add_argument("--change-id", required=True, help="Gerrit change identifier")
    parser.add_argument("--policy-score", type=int, required=True, help="Policy score from 0 to 100")
    parser.add_argument(
        "--security-findings",
        type=int,
        default=0,
        help="Number of open security findings",
    )
    parser.add_argument(
        "--required-reviewers",
        type=int,
        default=1,
        help="Number of approvals required before expert review",
    )
    parser.add_argument("--approvals", type=int, default=0, help="Current number of approvals")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    tests_group = parser.add_mutually_exclusive_group(required=True)
    tests_group.add_argument("--tests-passed", action="store_true", help="Mark automated tests as passing")
    tests_group.add_argument("--tests-failed", action="store_true", help="Mark automated tests as failing")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Execute the CLI entry point."""

    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.WARNING,
        format="%(levelname)s:%(name)s:%(message)s",
        stream=sys.stderr,
        force=True,
    )

    try:
        request = QualificationRequest(
            change_id=args.change_id,
            automated_tests_passed=args.tests_passed,
            policy_score=args.policy_score,
            security_findings=args.security_findings,
            required_reviewers=args.required_reviewers,
            approvals=args.approvals,
        )
        report = QualifierEngine().evaluate(request)
    except ValueError as error:
        LOGGER.exception("Invalid qualification input: %s", error)
        return 2

    print(json.dumps(report.as_dict(), indent=2, sort_keys=True))
    return 0 if report.approved else 1
