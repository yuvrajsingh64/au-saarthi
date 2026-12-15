"""Sanitized compliance audit logging, cost telemetry, and Content-Gap Radar."""

from __future__ import annotations

import os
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
    cost_usd: float = 0.0
    cache_hit: bool = False


class AuditLogger:
    """Thread-safe ring buffer + optional DynamoDB on-demand persistence for audit logs."""

    def __init__(self, maxlen: int = 250) -> None:
        self._events: Deque[AuditEvent] = deque(maxlen=maxlen)
        self._ddb_table = os.environ.get("AUDIT_DDB_TABLE", "").strip()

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
        cost_usd: float = 0.0,
        cache_hit: bool = False,
    ) -> None:
        ev = AuditEvent(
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
            cost_usd=round(cost_usd, 6),
            cache_hit=cache_hit,
        )
        self._events.appendleft(ev)

        if self._ddb_table:
            try:
                import boto3

                ddb = boto3.resource("dynamodb", region_name=os.environ.get("AWS_REGION", "ap-south-1"))
                ttl_epoch = int(datetime.now(timezone.utc).timestamp()) + 7 * 86400
                ddb.Table(self._ddb_table).put_item(
                    Item={
                        "session_id": ev.session_id,
                        "timestamp": ev.timestamp,
                        "sanitized_query": ev.sanitized_query,
                        "allowed": ev.allowed,
                        "block_reason": ev.block_reason or "NONE",
                        "grounded": ev.grounded,
                        "mode": ev.mode,
                        "latency_ms": str(ev.latency_ms),
                        "cost_usd": str(ev.cost_usd),
                        "ttl": ttl_epoch,
                    }
                )
            except Exception:
                pass

    def summary(self) -> Dict[str, object]:
        events = list(self._events)
        total = len(events)
        blocked = sum(1 for e in events if not e.allowed)
        pii_masked = sum(1 for e in events if e.pii_detected)
        grounded_count = sum(1 for e in events if e.grounded)
        cache_hits = sum(1 for e in events if e.cache_hit)
        avg_latency = round(sum(e.latency_ms for e in events) / total, 2) if total else 0.0
        total_cost_usd = round(sum(e.cost_usd for e in events), 6)
        avg_cost_usd = round(total_cost_usd / total, 6) if total else 0.0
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
            "cache_hits": cache_hits,
            "unanswered_gaps_count": len(gaps),
            "content_gaps": gaps[:20],
            "avg_latency_ms": avg_latency,
            "total_cost_usd": total_cost_usd,
            "avg_cost_usd": avg_cost_usd,
            "est_cost_per_1k_inr": round(avg_cost_usd * 1000.0 * 85.0, 2),
            "recent_events": [asdict(e) for e in events[:25]],
        }
