"""Sanitized compliance audit logging and observability metrics."""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Deque, Dict, List


@dataclass
class AuditEvent:
    timestamp: str
    session_id: str
    sanitized_query: str
    allowed: bool
    block_reason: str | None
    pii_detected: List[str]
    grounded: bool
    mode: str
    top_score: float
    cited_urls: List[str]
    latency_ms: float


class AuditLogger:
    """In-memory ring buffer storing redacted compliance audit events."""

    def __init__(self, maxlen: int = 200) -> None:
        self._events: Deque[AuditEvent] = deque(maxlen=maxlen)

    def record(
        self,
        *,
        session_id: str,
        sanitized_query: str,
        allowed: bool,
        block_reason: str | None,
        pii_detected: List[str],
        grounded: bool,
        mode: str,
        top_score: float,
        cited_urls: List[str],
        latency_ms: float,
    ) -> None:
        self._events.appendleft(
            AuditEvent(
                timestamp=datetime.now(timezone.utc).isoformat(),
                session_id=session_id,
                sanitized_query=sanitized_query,
                allowed=allowed,
                block_reason=block_reason,
                pii_detected=pii_detected,
                grounded=grounded,
                mode=mode,
                top_score=round(top_score, 4),
                cited_urls=cited_urls,
                latency_ms=round(latency_ms, 2),
            )
        )

    def summary(self) -> Dict[str, object]:
        events = list(self._events)
        total = len(events)
        blocked = sum(1 for e in events if not e.allowed)
        pii_masked = sum(1 for e in events if e.pii_detected)
        grounded_count = sum(1 for e in events if e.grounded)
        avg_latency = round(sum(e.latency_ms for e in events) / total, 2) if total else 0.0
        gaps = [
            {"query": e.sanitized_query, "timestamp": e.timestamp}
            for e in events
            if e.allowed and not e.grounded
        ]
        return {
            "total_queries": total,
            "blocked_queries": blocked,
            "pii_redactions": pii_masked,
            "grounded_answers": grounded_count,
            "unanswered_gaps_count": len(gaps),
            "content_gaps": gaps[:20],
            "avg_latency_ms": avg_latency,
            "recent_events": [asdict(e) for e in events[:25]],
        }
