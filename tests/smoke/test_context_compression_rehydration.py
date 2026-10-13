import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from qwen3_coder_next.context_compression import (
    ContextPackage,
    ContextRehydrator,
    EvidenceChunk,
    GraphEvidenceRehydrator,
    MemoryEvidenceRehydrator,
    RepositoryEvidenceRehydrator,
    SourcePlan,
    SourcePlanEntry,
)
from qwen3_coder_next.graph import GraphNode, GraphSnapshot, GraphStore, NodeKind
from qwen3_coder_next.memory import MemoryItem, MemoryTier, SessionMemoryStore
from qwen3_coder_next.repo_intelligence.schemas import RepoSnapshot, SummaryRecord


class ContextCompressionRehydrationTests(unittest.TestCase):
    def test_repository_rehydrator_resolves_and_rejects_missing_location(self):
        snapshot = RepoSnapshot("repo", ".", "snap", "2026-01-01T00:00:00Z", 0, 0, "hash", summaries=(SummaryRecord("sum", "src/a.py", "purpose", "2026-01-01T00:00:00Z"),))
        adapter = RepositoryEvidenceRehydrator(snapshot, "repo", retrieval_timestamp="2026-01-01T00:00:00Z", confidence=0.95)
        self.assertEqual(adapter("src/a.py").excerpt, "purpose")
        with self.assertRaises(ValueError):
            adapter("src/deleted.py")

    def test_repository_source_mutation_is_rejected_by_context_rehydrator(self):
        old = RepoSnapshot("repo", ".", "snap", "2026-01-01T00:00:00Z", 0, 0, "hash-a", summaries=(SummaryRecord("sum", "src/a.py", "old", "2026-01-01T00:00:00Z"),))
        changed = RepoSnapshot("repo", ".", "snap-2", "2026-01-02T00:00:00Z", 0, 0, "hash-b", summaries=(SummaryRecord("sum-2", "src/a.py", "changed", "2026-01-02T00:00:00Z"),))
        package = ContextPackage("p", "task", (EvidenceChunk("repo", "src/a.py", "old", 1, 1, ("hash-a", "snap"), 1, "2026-01-01T00:00:00Z", .8),), "brief", 1, provenance_map={"repo": ("src/a.py",)})
        with self.assertRaises(ValueError):
            ContextRehydrator().rehydrate(package, SourcePlan((SourcePlanEntry("repo", "repository_snapshot", "hash-b", 1.0),)), {"repo": RepositoryEvidenceRehydrator(changed, "repo", retrieval_timestamp="2026-01-02T00:00:00Z", confidence=.95)})

    def test_graph_rehydrator_is_snapshot_scoped(self):
        with tempfile.TemporaryDirectory() as directory:
            node = GraphNode.create("repo", NodeKind.FUNCTION, "run", "run", "main.py", "python", "rev")
            store = GraphStore(Path(directory))
            store.publish(GraphSnapshot("snap", "repo", "rev", (node,), ()))
            adapter = GraphEvidenceRehydrator(store, "repo", "graph", retrieval_timestamp="2026-01-01T00:00:00Z", confidence=0.95)
            self.assertEqual(adapter("main.py").excerpt, "run")
            with self.assertRaises(ValueError):
                GraphEvidenceRehydrator(store, "other-repo", "graph", retrieval_timestamp="2026-01-01T00:00:00Z", confidence=0.95)("main.py")

    def test_graph_source_mutation_is_rejected_by_context_rehydrator(self):
        with tempfile.TemporaryDirectory() as directory:
            node = GraphNode.create("repo", NodeKind.FUNCTION, "run", "run", "main.py", "python", "rev")
            changed = GraphNode.create("repo", NodeKind.FUNCTION, "run", "changed", "main.py", "python", "rev-2")
            store = GraphStore(Path(directory))
            store.publish(GraphSnapshot("snap", "repo", "rev", (node,), ()))
            package = ContextPackage("p", "task", (EvidenceChunk("graph", "main.py", "run", 1, 1, ("snap",), 1, "2026-01-01T00:00:00Z", .7),), "brief", 1, provenance_map={"graph": ("main.py",)})
            store.publish(GraphSnapshot("snap-2", "repo", "rev-2", (changed,), ()))
            with self.assertRaises(ValueError):
                ContextRehydrator().rehydrate(package, SourcePlan((SourcePlanEntry("graph", "graph_snapshot", "snap-2", 1.0),)), {"graph": GraphEvidenceRehydrator(store, "repo", "graph", retrieval_timestamp="2026-01-02T00:00:00Z", confidence=.95)})

    def test_memory_rehydrator_enforces_owner_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            store = SessionMemoryStore(path)
            item = MemoryItem("mem-1", MemoryTier.SESSION, "task", "remembered", "test", datetime(2026, 1, 1, tzinfo=UTC), "high", references=("mem-1",))
            store.append_memory_item("session-1", item)
            adapter = MemoryEvidenceRehydrator(store, "session-1", "memory", "fp", confidence=0.9)
            self.assertEqual(adapter("mem-1").excerpt, "remembered")
            with self.assertRaises(Exception):
                MemoryEvidenceRehydrator(store, "session-2", "memory", "fp", confidence=0.9)("mem-1")

    def test_memory_source_mutation_is_rejected_by_context_rehydrator(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SessionMemoryStore(Path(directory) / "session.json")
            item = MemoryItem("mem-1", MemoryTier.SESSION, "task", "old", "test", datetime(2026, 1, 1, tzinfo=UTC), "high", references=("mem-1",))
            store.append_memory_item("session-1", item)
            package = ContextPackage("p", "task", (EvidenceChunk("memory", "mem-1", "old", 1, 1, ("fp", "mem-1"), 1, "2026-01-01T00:00:00+00:00", .6),), "brief", 1, provenance_map={"memory": ("mem-1",)})
            changed = SessionMemoryStore.from_dict(store.to_dict())
            changed._session_states["session-1"] = changed._session_states["session-1"].append_memory_item(MemoryItem("mem-2", MemoryTier.SESSION, "task", "changed", "test", datetime(2026, 1, 2, tzinfo=UTC), "high", references=("mem-1",)))
            with self.assertRaises(ValueError):
                ContextRehydrator().rehydrate(package, SourcePlan((SourcePlanEntry("memory", "memory", "fp", 1.0),)), {"memory": MemoryEvidenceRehydrator(changed, "session-1", "memory", "fp", confidence=.9)})


if __name__ == "__main__":
    unittest.main()
