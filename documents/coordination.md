# Part 12 Coordination Foundation

This document records the Phase 1 boundary implemented for multi-agent coordination.

## Contracts

`qwen3_coder_next.coordination.contracts` defines immutable, versioned contracts for
`WorkItem`, `TransitionDecision`, `MergeResult`, `CoordinationEvent`, and
`StateSnapshot`. Work-item states use the specification's vocabulary: pending,
assigned, blocked, executing, awaiting_merge, awaiting_review, escalated,
completed, and aborted.

`CoordinationEvent` requires an explicit event ID, type, timestamp, actor, payload,
and trace ID. Event IDs created by `CoordinationEvent.create` are deterministic
hashes of the canonical event content. Timestamps are supplied by the event
producer; replay does not read the wall clock.

## Replay and append-only history

`AppendOnlyEventStore` preserves event order and rejects duplicate event IDs.
`CoordinationReducer` reconstructs immutable `StateSnapshot` values from a complete
history or from a snapshot plus its event tail. Replay rejects unsupported schema
versions, unknown work items, duplicate events, out-of-order timestamps, and
illegal state transitions. Equivalent valid histories produce equivalent materialized
state.

The current store is a backend-neutral in-process boundary. The Part 12 PDF requires
append-only events and restart reconstruction but does not select a production
database or broker. Durable storage, task registry/leases, dependency scheduling,
routing, arbitration, LangGraph coordination, and agent workflows remain later
phases.
