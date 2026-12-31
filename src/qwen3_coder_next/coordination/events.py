"""Append-only coordination history and deterministic replay."""
from __future__ import annotations

from dataclasses import replace
from typing import Iterable

from .contracts import CoordinationEvent, EventType, StateSnapshot, WorkItem, WorkItemState


class ReplayError(ValueError):
    """Raised when an event history cannot be applied deterministically."""


_TRANSITIONS = {
    WorkItemState.PENDING: {WorkItemState.ASSIGNED, WorkItemState.BLOCKED, WorkItemState.ABORTED},
    WorkItemState.ASSIGNED: {WorkItemState.EXECUTING, WorkItemState.BLOCKED, WorkItemState.ABORTED},
    WorkItemState.EXECUTING: {WorkItemState.AWAITING_REVIEW, WorkItemState.AWAITING_MERGE, WorkItemState.COMPLETED, WorkItemState.BLOCKED, WorkItemState.ABORTED},
    WorkItemState.AWAITING_MERGE: {WorkItemState.AWAITING_REVIEW, WorkItemState.COMPLETED, WorkItemState.BLOCKED},
    WorkItemState.AWAITING_REVIEW: {WorkItemState.COMPLETED, WorkItemState.BLOCKED, WorkItemState.ESCALATED},
    WorkItemState.BLOCKED: {WorkItemState.PENDING, WorkItemState.EXECUTING, WorkItemState.ESCALATED, WorkItemState.ABORTED},
    WorkItemState.ESCALATED: {WorkItemState.PENDING, WorkItemState.ABORTED},
}


class CoordinationReducer:
    def replay(self, events: Iterable[CoordinationEvent], snapshot: StateSnapshot | None = None) -> StateSnapshot:
        items = {item.id: item for item in (snapshot.items if snapshot else ())}
        seen = set()
        after_snapshot = snapshot is None
        last = snapshot.last_event_id if snapshot else ""
        previous_timestamp = ""
        for event in events:
            if not isinstance(event, CoordinationEvent):
                raise ReplayError("event history contains an invalid event.")
            if event.event_id in seen:
                raise ReplayError(f"duplicate event: {event.event_id}")
            seen.add(event.event_id)
            if previous_timestamp and event.timestamp < previous_timestamp:
                raise ReplayError("event history is out of chronological order")
            previous_timestamp = event.timestamp
            if snapshot and not after_snapshot:
                if event.event_id == snapshot.last_event_id:
                    after_snapshot = True
                continue
            try:
                items = self._apply(items, event)
            except (KeyError, ValueError) as exc:
                raise ReplayError(str(exc)) from exc
            last = event.event_id
        return StateSnapshot(tuple(items.values()), last)

    def _apply(self, items: dict[str, WorkItem], event: CoordinationEvent) -> dict[str, WorkItem]:
        data = dict(event.payload)
        if event.type is EventType.CREATED:
            item = WorkItem(data["work_item_id"], data["goal"], data["owner_role"], WorkItemState.PENDING, tuple(filter(None, data.get("dependencies", "").split(","))), tuple(filter(None, data.get("artifacts", "").split(","))), tuple(filter(None, data.get("exit_criteria", "").split(","))))
            if item.id in items:
                raise ReplayError(f"work item already exists: {item.id}")
            items[item.id] = item
            return items
        item_id = data["work_item_id"]
        if item_id not in items:
            raise ReplayError(f"unknown work item: {item_id}")
        item = items[item_id]
        target = WorkItemState(data["to_state"])
        if target not in _TRANSITIONS.get(item.state, set()):
            raise ReplayError(f"illegal transition: {item.state.value} -> {target.value}")
        items[item_id] = replace(item, state=target)
        return items


class AppendOnlyEventStore:
    """Backend-neutral append-only boundary; production storage is deferred."""

    def __init__(self) -> None:
        self._events: list[CoordinationEvent] = []

    def append(self, event: CoordinationEvent) -> None:
        if any(existing.event_id == event.event_id for existing in self._events):
            raise ReplayError(f"duplicate event: {event.event_id}")
        self._events.append(event)

    def events(self) -> tuple[CoordinationEvent, ...]:
        return tuple(self._events)

    def replay(self, snapshot: StateSnapshot | None = None) -> StateSnapshot:
        return CoordinationReducer().replay(self._events, snapshot)
