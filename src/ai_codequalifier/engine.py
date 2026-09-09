"""Qualification engine orchestration."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable

from .checks import (
    automated_tests_check,
    policy_score_check,
    reviewer_approval_check,
    security_findings_check,
)
from .models import CheckResult, QualificationReport, QualificationRequest

LOGGER = logging.getLogger(__name__)

Check = Callable[[QualificationRequest, int], CheckResult]


@dataclass(frozen=True)
class QualifierConfig:
    """Configuration values that shape qualification behaviour."""

    min_policy_score: int = 80

    def __post_init__(self) -> None:
        if not 0 <= self.min_policy_score <= 100:
            raise ValueError("min_policy_score must be between 0 and 100")


@dataclass
class QualifierEngine:
    """Run a set of qualification checks against an incoming change request."""

    config: QualifierConfig = field(default_factory=QualifierConfig)
    checks: tuple[Check, ...] = (
        automated_tests_check,
        policy_score_check,
        security_findings_check,
        reviewer_approval_check,
    )

    def evaluate(self, request: QualificationRequest) -> QualificationReport:
        """Evaluate a change request and return a structured qualification report."""

        LOGGER.info("Evaluating change %s", request.change_id)
        results = tuple(check(request, self.config.min_policy_score) for check in self.checks)
        approved = all(result.passed for result in results)
        if approved:
            LOGGER.info("Change %s is approved for expert review", request.change_id)
        else:
            LOGGER.warning(
                "Change %s is blocked by checks: %s",
                request.change_id,
                ", ".join(result.name for result in results if not result.passed),
            )
        return QualificationReport(
            change_id=request.change_id,
            approved=approved,
            results=results,
        )
