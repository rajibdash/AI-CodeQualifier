"""Validated data models used by the qualification workflow."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class QualificationRequest:
    """Input data required to decide whether a change can move to review."""

    change_id: str
    automated_tests_passed: bool
    policy_score: int
    security_findings: int
    required_reviewers: int
    approvals: int

    def __post_init__(self) -> None:
        if not self.change_id.strip():
            raise ValueError("change_id must not be empty")
        if not 0 <= self.policy_score <= 100:
            raise ValueError("policy_score must be between 0 and 100")
        if self.security_findings < 0:
            raise ValueError("security_findings must not be negative")
        if self.required_reviewers < 0:
            raise ValueError("required_reviewers must not be negative")
        if self.approvals < 0:
            raise ValueError("approvals must not be negative")


@dataclass(frozen=True)
class CheckResult:
    """Single check outcome produced by a qualification rule."""

    name: str
    passed: bool
    message: str

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class QualificationReport:
    """Aggregated qualification outcome returned to callers."""

    change_id: str
    approved: bool
    results: tuple[CheckResult, ...]

    @property
    def failed_checks(self) -> list[str]:
        return [result.name for result in self.results if not result.passed]

    def as_dict(self) -> dict[str, object]:
        return {
            "change_id": self.change_id,
            "approved": self.approved,
            "failed_checks": self.failed_checks,
            "results": [result.as_dict() for result in self.results],
        }
