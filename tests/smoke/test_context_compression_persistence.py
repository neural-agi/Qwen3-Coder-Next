import json
import tempfile
import unittest
from pathlib import Path

from qwen3_coder_next.context_compression import BudgetReport, CompressionConfig, ContextPackage, ContextPackagePersistence
from qwen3_coder_next.memory import ProjectMemoryStore, SessionMemoryStore


class ContextPackagePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.config = CompressionConfig(100, .5, "extractive", .8, .5)
        self.package = ContextPackage("package-1", "task-1", budget_used=0, coverage_notes=("omitted:none",))
        self.report = BudgetReport(100, 0, 0)

    def test_session_round_trip_survives_fresh_store_instance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            ContextPackagePersistence(session_store=SessionMemoryStore(path)).save_session("session-1", self.package, self.report, self.config, source_fingerprints=("snapshot-1",))
            restored = ContextPackagePersistence(session_store=SessionMemoryStore(path)).restore_session("session-1", "package-1", self.config, expected_source_fingerprints=("snapshot-1",))
            self.assertEqual(restored, (self.package, self.report))

    def test_project_round_trip_and_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.json"
            ContextPackagePersistence(project_store=ProjectMemoryStore(path)).save_project("project-1", self.package, self.report, self.config)
            persistence = ContextPackagePersistence(project_store=ProjectMemoryStore(path))
            self.assertEqual(persistence.restore_project("project-1", "package-1", self.config), (self.package, self.report))
            with self.assertRaises(ValueError):
                persistence.restore_project("project-2", "package-1", self.config)

    def test_stale_source_budget_schema_and_corrupt_entries_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            store = SessionMemoryStore(path)
            ContextPackagePersistence(session_store=store).save_session("session-1", self.package, self.report, self.config, source_fingerprints=("snapshot-1",))
            persistence = ContextPackagePersistence(session_store=SessionMemoryStore(path))
            with self.assertRaises(ValueError):
                persistence.restore_session("session-1", "package-1", self.config, expected_source_fingerprints=("stale",))
            with self.assertRaises(ValueError):
                persistence.restore_session("session-1", "package-1", CompressionConfig(1, .5, "extractive", .8, .5))
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["session_states"][0]["memory_items"][0]["content"] = "{broken"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                ContextPackagePersistence(session_store=SessionMemoryStore(path)).restore_session("session-1", "package-1", self.config)


if __name__ == "__main__":
    unittest.main()
