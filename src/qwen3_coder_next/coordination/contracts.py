"""Immutable, versioned Part 12 coordination contracts."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

COORDINATION_SCHEMA_VERSION = 1
AGENT_ROLE_SCHEMA_VERSION = 1


def _text(value: object, name: str, *, empty: bool = False) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise ValueError(f"{name} must be non-empty text.")
    return value if empty else value.strip()


def _texts(value: object, name: str) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)):
        raise ValueError(f"{name} must be a collection of text.")
    try:
        result = tuple(value or ())  # type: ignore[arg-type]
    except TypeError as exc:
        raise ValueError(f"{name} must be a collection of text.") from exc
    if any(not isinstance(item, str) or not item.strip() for item in result):
        raise ValueError(f"{name} contains invalid text.")
    return tuple(sorted(set(item.strip() for item in result)))


def _mapping(value: object, name: str) -> tuple[tuple[str, str], ...]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be a mapping.")
    items = []
    for key, item in value.items():
        items.append((_text(key, f"{name} key"), _text(item, f"{name} value", empty=True)))
    return tuple(sorted(items))


class WorkItemState(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    BLOCKED = "blocked"
    EXECUTING = "executing"
    AWAITING_MERGE = "awaiting_merge"
    AWAITING_REVIEW = "awaiting_review"
    ESCALATED = "escalated"
    COMPLETED = "completed"
    ABORTED = "aborted"


class EventType(str, Enum):
    CREATED = "created"
    ASSIGNED = "assigned"
    TRANSITIONED = "transitioned"
    COMPLETED = "completed"
    RETRIED = "retried"
    MERGED = "merged"
    ESCALATED = "escalated"
    ABORTED = "aborted"


@dataclass(frozen=True, slots=True)
class WorkItem:
    id: str
    goal: str
    owner_role: str
    state: WorkItemState = WorkItemState.PENDING
    dependencies: tuple[str, ...] = field(default_factory=tuple)
    artifacts: tuple[str, ...] = field(default_factory=tuple)
    exit_criteria: tuple[str, ...] = field(default_factory=tuple)
    schema_version: int = COORDINATION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _text(self.id, "id"))
        object.__setattr__(self, "goal", _text(self.goal, "goal"))
        object.__setattr__(self, "owner_role", _text(self.owner_role, "owner_role"))
        object.__setattr__(self, "state", self.state if isinstance(self.state, WorkItemState) else WorkItemState(self.state))
        for name in ("dependencies", "artifacts", "exit_criteria"):
            object.__setattr__(self, name, _texts(getattr(self, name), name))

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "goal": self.goal, "owner_role": self.owner_role, "state": self.state.value, "dependencies": list(self.dependencies), "artifacts": list(self.artifacts), "exit_criteria": list(self.exit_criteria), "schema_version": self.schema_version}


@dataclass(frozen=True, slots=True)
class TransitionDecision:
    from_state: WorkItemState
    to_state: WorkItemState
    allowed: bool
    reason: str
    evidence_ref: str = ""
    schema_version: int = COORDINATION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        object.__setattr__(self, "from_state", self.from_state if isinstance(self.from_state, WorkItemState) else WorkItemState(self.from_state))
        object.__setattr__(self, "to_state", self.to_state if isinstance(self.to_state, WorkItemState) else WorkItemState(self.to_state))
        if not isinstance(self.allowed, bool):
            raise ValueError("allowed must be boolean.")
        object.__setattr__(self, "reason", _text(self.reason, "reason"))
        object.__setattr__(self, "evidence_ref", _text(self.evidence_ref, "evidence_ref", empty=True))


@dataclass(frozen=True, slots=True)
class MergeResult:
    inputs: tuple[str, ...]
    conflict_policy: str
    resolution: str
    output_ref: str
    schema_version: int = COORDINATION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        object.__setattr__(self, "inputs", _texts(self.inputs, "inputs"))
        for name in ("conflict_policy", "resolution", "output_ref"):
            object.__setattr__(self, name, _text(getattr(self, name), name))


@dataclass(frozen=True, slots=True)
class CoordinationEvent:
    event_id: str
    type: EventType
    timestamp: str
    actor: str
    payload: tuple[tuple[str, str], ...]
    trace_id: str
    schema_version: int = COORDINATION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        for name in ("event_id", "timestamp", "actor", "trace_id"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        object.__setattr__(self, "type", self.type if isinstance(self.type, EventType) else EventType(self.type))
        object.__setattr__(self, "payload", _mapping(dict(self.payload), "payload"))
        if self.schema_version != COORDINATION_SCHEMA_VERSION:
            raise ValueError(f"unsupported coordination schema version: {self.schema_version}")

    @classmethod
    def create(cls, event_type: EventType | str, timestamp: str, actor: str, payload: Mapping[str, str], trace_id: str) -> "CoordinationEvent":
        normalized = _mapping(payload, "payload")
        canonical = json.dumps({"type": str(event_type.value if isinstance(event_type, EventType) else event_type), "timestamp": timestamp, "actor": actor, "payload": normalized, "trace_id": trace_id}, sort_keys=True, separators=(",", ":"))
        event_id = "event:" + hashlib.sha256(canonical.encode()).hexdigest()
        return cls(event_id, event_type, timestamp, actor, normalized, trace_id)

    def to_dict(self) -> dict[str, Any]:
        return {"event_id": self.event_id, "type": self.type.value, "timestamp": self.timestamp, "actor": self.actor, "payload": dict(self.payload), "trace_id": self.trace_id, "schema_version": self.schema_version}

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "CoordinationEvent":
        if not isinstance(payload, Mapping):
            raise ValueError("coordination event payload must be a mapping.")
        return cls(payload["event_id"], EventType(payload["type"]), payload["timestamp"], payload["actor"], _mapping(payload["payload"], "payload"), payload["trace_id"], payload.get("schema_version", COORDINATION_SCHEMA_VERSION))


@dataclass(frozen=True, slots=True)
class StateSnapshot:
    items: tuple[WorkItem, ...] = ()
    last_event_id: str = ""
    schema_version: int = COORDINATION_SCHEMA_VERSION

    def __post_init__(self) -> None:
        items = tuple(sorted(self.items, key=lambda item: item.id))
        if len({item.id for item in items}) != len(items):
            raise ValueError("snapshot contains duplicate work-item IDs.")
        object.__setattr__(self, "items", items)
        object.__setattr__(self, "last_event_id", _text(self.last_event_id, "last_event_id", empty=True))
