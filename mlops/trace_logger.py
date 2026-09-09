"""Structured JSONL trace logger for CodeQualifier validation artifacts."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


@dataclass(slots=True)
class TraceEvent:
    """One validation event captured for later evaluation."""

    tool: str
    target: str
    status: str
    findings_count: int = 0
    metadata: dict[str, object] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class TraceLogger:
    """Append-only JSONL logger used by local analyzers."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log_event(
        self,
        tool: str,
        target: str,
        status: str,
        findings_count: int = 0,
        metadata: dict[str, object] | None = None,
    ) -> TraceEvent:
        """Append a trace event and return it."""

        event = TraceEvent(
            tool=tool,
            target=target,
            status=status,
            findings_count=findings_count,
            metadata=dict(metadata or {}),
        )
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(event), sort_keys=True) + "\n")
        return event

    def load_events(self) -> list[TraceEvent]:
        """Load all previously written trace events."""

        if not self.path.exists():
            return []
        events: list[TraceEvent] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            events.append(TraceEvent(**payload))
        return events

    def summarize(self, events: Iterable[TraceEvent] | None = None) -> dict[str, object]:
        """Produce a compact summary suitable for metrics evaluation."""

        loaded_events = list(events if events is not None else self.load_events())
        status_counts: dict[str, int] = {}
        tool_counts: dict[str, int] = {}
        findings_total = 0
        for event in loaded_events:
            status_counts[event.status] = status_counts.get(event.status, 0) + 1
            tool_counts[event.tool] = tool_counts.get(event.tool, 0) + 1
            findings_total += event.findings_count
        return {
            "event_count": len(loaded_events),
            "status_counts": status_counts,
            "tool_counts": tool_counts,
            "findings_total": findings_total,
        }
