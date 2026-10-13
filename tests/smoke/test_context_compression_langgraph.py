import os
import subprocess
import sys
import tempfile
import unittest

from qwen3_coder_next.context_compression import (
    CompressionConfig,
    ContextCompressionPipeline,
    ContextGraphState,
    ContextRetriever,
    EvidenceChunk,
    LangGraphContextRunner,
    SourceSpec,
    UnsupportedGraphStateVersion,
    validate_graph_state,
)


class FixtureAdapter:
    source_type = "fixture"

    def retrieve(self, request, source):
        return (EvidenceChunk(source.source_id, "src/app.py", "Error: missing configuration", 1.0, 1.0, (source.fingerprint,), retrieval_timestamp="2026-01-01T00:00:00Z", confidence=.95),)


class LangGraphIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.directory.name, "checkpoints.sqlite")
        self.pipeline = ContextCompressionPipeline(ContextRetriever((FixtureAdapter(),)))
        self.raw = {"task_id": "task-graph", "agent_role": "planner", "intent": "inspect error", "token_budget": 100, "seed_sources": ("fixture",), "freshness_window": 0}
        self.sources = (SourceSpec("fixture", "fixture", "snapshot-1"),)
        self.config = CompressionConfig(100, .5, "extractive", .8, .5)

    def tearDown(self):
        self.directory.cleanup()

    def test_successful_execution_preserves_package_identity_and_provenance(self):
        state = LangGraphContextRunner(self.pipeline, self.db).run("thread-a", self.raw, self.sources, self.config)
        self.assertEqual(state["terminal_status"], "success")
        self.assertTrue(state["package_id"])
        self.assertEqual(state["package_provenance"], (("fixture", ("src/app.py",)),))
        self.assertLessEqual(state["package_budget_used"], self.config.max_tokens)

    def test_restart_restores_state_in_a_separate_process(self):
        runner = LangGraphContextRunner(self.pipeline, self.db)
        first = runner.run("thread-a", self.raw, self.sources, self.config)
        script = "from qwen3_coder_next.context_compression import LangGraphContextRunner, ContextCompressionPipeline, ContextRetriever\n" \
                 "runner = LangGraphContextRunner(ContextCompressionPipeline(ContextRetriever()), r'''%s''')\n" \
                 "state = runner.state('thread-a')\n" \
                 "assert state['package_id'] == r'''%s'''\n" \
                 "print('restart-ok')\n" % (self.db, first["package_id"])
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True)
        self.assertIn("restart-ok", result.stdout)

    def test_thread_isolation(self):
        runner = LangGraphContextRunner(self.pipeline, self.db)
        first = runner.run("thread-a", self.raw, self.sources, self.config)
        second = runner.run("thread-b", {**self.raw, "task_id": "other"}, self.sources, self.config)
        self.assertNotEqual(first["package_id"], second["package_id"])
        self.assertEqual(runner.state("thread-a")["package_id"], first["package_id"])
        self.assertEqual(runner.state("thread-b")["package_id"], second["package_id"])

    def test_interrupt_and_resume_does_not_repeat_terminal_pipeline(self):
        runner = LangGraphContextRunner(self.pipeline, self.db)
        paused = runner.run("thread-a", self.raw, self.sources, self.config, interrupt_before=True)
        self.assertEqual(paused["terminal_status"], "pending")
        resumed = runner.resume("thread-a")
        repeated = runner.resume("thread-a")
        self.assertEqual(resumed["terminal_status"], "success")
        self.assertEqual(resumed, repeated)

    def test_state_version_and_privacy_contract(self):
        state = LangGraphContextRunner(self.pipeline, self.db).run("thread-a", self.raw, self.sources, self.config)
        self.assertEqual(state["state_schema_version"], 1)
        self.assertNotIn("raw_request", state)
        self.assertNotIn("excerpt", state)
        self.assertNotIn("secret", state)
        with self.assertRaises(UnsupportedGraphStateVersion):
            validate_graph_state({"state_schema_version": 999, "thread_id": "thread-a"})

    def test_corrupt_database_fails_explicitly(self):
        with open(self.db, "wb") as handle:
            handle.write(b"not a sqlite database")
        with self.assertRaises(Exception):
            LangGraphContextRunner(self.pipeline, self.db).state("thread-a")


if __name__ == "__main__":
    unittest.main()
