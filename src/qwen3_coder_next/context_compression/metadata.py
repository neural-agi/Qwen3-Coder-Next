"""Validation helpers for source-specific retrieval metadata."""
from __future__ import annotations

from datetime import datetime
import math


def validate_retrieval_timestamp(value: str, *, field: str = "retrieval_timestamp") -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty ISO-8601 timestamp.")
    normalized = value.strip()
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{field} must include an explicit timezone.")
    return normalized


def validate_confidence(value: float, *, source_type: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{source_type} confidence must be a finite number between 0 and 1.")
    return float(value)


CONFIDENCE_METHOD_ID = "evidence-support-v1"


def policy_confidence(source_type: str, *, evidence_kind: str = "direct", memory_label: str | None = None) -> float | None:
    """Return the frozen evidence-support-v1 score, or None when ineligible."""
    if source_type == "repository":
        return {"direct": 0.95, "normalized": 0.90}.get(evidence_kind)
    if source_type == "graph":
        return {"direct": 0.95, "one-hop": 0.85}.get(evidence_kind)
    if source_type == "memory":
        return {"high": 0.90, "medium": 0.70, "low": 0.40}.get((memory_label or "").lower())
    return None
