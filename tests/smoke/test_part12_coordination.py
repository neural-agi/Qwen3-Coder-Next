import unittest

from qwen3_coder_next.coordination import (
    AppendOnlyEventStore,
    CoordinationEvent,
    CoordinationReducer,
    EventType,
    ReplayError,
    WorkItemState,
)


def created():
    return CoordinationEvent.create(EventType.CREATED, "2026-01-01T00:00:00Z", "planner", {"work_item_id": "w1", "goal": "implement", "owner_role": "coding"}, "trace-1")


class CoordinationTests(unittest.TestCase):
    def test_contracts_are_deterministic_and_round_trip(self):
        a = created()
        b = CoordinationEvent.create(EventType.CREATED, a.timestamp, a.actor, {"owner_role": "coding", "goal": "implement", "work_item_id": "w1"}, a.trace_id)
        self.assertEqual(a, b)
        self.assertEqual(a.to_dict(), b.to_dict())
        self.assertEqual(a, CoordinationEvent.from_dict(a.to_dict()))

    def test_replay_and_transition_validation(self):
        store = AppendOnlyEventStore()
        store.append(created())
        store.append(CoordinationEvent.create(EventType.TRANSITIONED, "2026-01-01T00:00:01Z", "planner", {"work_item_id": "w1", "to_state": "assigned"}, "trace-1"))
        state = store.replay()
        self.assertEqual(state.items[0].state, WorkItemState.ASSIGNED)
        store.append(CoordinationEvent.create(EventType.TRANSITIONED, "2026-01-01T00:00:02Z", "planner", {"work_item_id": "w1", "to_state": "completed"}, "trace-1"))
        with self.assertRaises(ReplayError):
            store.replay()

    def test_duplicate_and_illegal_history_rejected(self):
        event = created()
        with self.assertRaises(ReplayError):
            CoordinationReducer().replay([event, event])
        illegal = CoordinationEvent.create(EventType.TRANSITIONED, "2026-01-01T00:00:01Z", "planner", {"work_item_id": "w1", "to_state": "completed"}, "trace-1")
        with self.assertRaises(ReplayError):
            CoordinationReducer().replay([event, illegal])
        earlier = CoordinationEvent.create(EventType.TRANSITIONED, "2025-01-01T00:00:00Z", "planner", {"work_item_id": "w1", "to_state": "assigned"}, "trace-1")
        with self.assertRaises(ReplayError):
            CoordinationReducer().replay([event, earlier])

    def test_fresh_reducer_and_snapshot_tail_are_equivalent(self):
        first = created()
        second = CoordinationEvent.create(EventType.TRANSITIONED, "2026-01-01T00:00:01Z", "planner", {"work_item_id": "w1", "to_state": "assigned"}, "trace-1")
        events = [first, second]
        full = CoordinationReducer().replay(events)
        snapshot = CoordinationReducer().replay([first])
        tail = CoordinationReducer().replay(events, snapshot)
        self.assertEqual(full, tail)
        self.assertEqual(full, CoordinationReducer().replay(events))

    def test_invalid_contracts_and_versions_rejected(self):
        with self.assertRaises(ValueError):
            CoordinationEvent.create(EventType.CREATED, "", "planner", {}, "trace")
        with self.assertRaises(ValueError):
            CoordinationEvent("e", EventType.CREATED, "t", "a", (), "trace", 99)


if __name__ == "__main__":
    unittest.main()
