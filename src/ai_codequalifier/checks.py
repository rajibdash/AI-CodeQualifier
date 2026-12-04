"""Independent qualification checks used by the engine."""

from __future__ import annotations

import logging

from .models import CheckResult, QualificationRequest

LOGGER = logging.getLogger(__name__)


def automated_tests_check(request: QualificationRequest, _: int) -> CheckResult:
    """Require the automated test suite to pass before review."""

    passed = request.automated_tests_passed
    LOGGER.debug("automated_tests_check=%s for %s", passed, request.change_id)
    return CheckResult(
        name="automated_tests",
        passed=passed,
        message="Automated tests passed." if passed else "Automated tests failed.",
    )


def policy_score_check(request: QualificationRequest, min_policy_score: int) -> CheckResult:
    """Require the policy score to meet the configured minimum threshold."""

    passed = request.policy_score >= min_policy_score
    LOGGER.debug(
        "policy_score_check=%s for %s (score=%s threshold=%s)",
        passed,
        request.change_id,
        request.policy_score,
        min_policy_score,
    )
    return CheckResult(
        name="policy_score",
        passed=passed,
        message=(
            f"Policy score {request.policy_score} meets the threshold {min_policy_score}."
            if passed
            else f"Policy score {request.policy_score} is below the threshold {min_policy_score}."
        ),
    )


def security_findings_check(request: QualificationRequest, _: int) -> CheckResult:
    """Require the change to be free of known security findings."""

    passed = request.security_findings == 0
    LOGGER.debug(
        "security_findings_check=%s for %s (findings=%s)",
        passed,
        request.change_id,
        request.security_findings,
    )
    return CheckResult(
        name="security_findings",
        passed=passed,
        message=(
            "No security findings detected."
            if passed
            else f"{request.security_findings} security finding(s) require remediation."
        ),
    )


def reviewer_approval_check(request: QualificationRequest, _: int) -> CheckResult:
    """Require enough reviewer approvals for the configured policy."""

    passed = request.approvals >= request.required_reviewers
    LOGGER.debug(
        "reviewer_approval_check=%s for %s (approvals=%s required=%s)",
        passed,
        request.change_id,
        request.approvals,
        request.required_reviewers,
    )
    return CheckResult(
        name="reviewer_approvals",
        passed=passed,
        message=(
            "Reviewer approval requirement is satisfied."
            if passed
            else "Reviewer approval requirement is not satisfied."
        ),
    )
