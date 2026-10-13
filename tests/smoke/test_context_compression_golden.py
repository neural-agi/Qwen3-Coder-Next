import unittest

from qwen3_coder_next.context_compression import CompressionConfig, ContextCompressionPipeline, ContextRetriever, EvidenceChunk, SourceSpec


class GoldenAdapter:
    source_type = "fixture"

    def __init__(self, excerpt="Error: missing config", timestamp="2026-01-01T00:00:00Z"):
        self.excerpt = excerpt
        self.timestamp = timestamp

    def retrieve(self, request, source):
        return (EvidenceChunk(source.source_id, "src/app.py", self.excerpt, 1, 1, (source.fingerprint,), 1, self.timestamp, .9),)


class ContextCompressionGoldenTests(unittest.TestCase):
    def _run(self, adapter):
        return ContextCompressionPipeline(ContextRetriever((adapter,))).run(
            {"task_id": "golden-task", "agent_role": "planner", "intent": "inspect failure", "token_budget": 100, "seed_sources": ("repo",), "freshness_window": 0},
            (SourceSpec("repo", "fixture", "snapshot-1"),),
            CompressionConfig(100, .5, "extractive", .8, .5),
            5,
        ).package.to_dict()

    def test_fixed_package_matches_golden_and_repeats_exactly(self):
        expected = {
            "budget_used": 16,
            "compressed_brief": "Intent: inspect failure\n[repo] src/app.py: Error: missing config",
            "coverage_notes": ["included:repo:src/app.py"],
            "omissions": [],
            "package_id": "context-package:cc1e614ea4a80daaac3841df0b5472c09ef638c94efc53cf7b6c47dead2a95ed",
            "provenance_map": {"repo": ["src/app.py"]},
            "schema_version": 1,
            "selected_chunks": [{"confidence": .9, "confidence_method_id": "evidence-support-v1", "excerpt": "Error: missing config", "location": "src/app.py", "provenance": ["snapshot-1", "source:repo"], "recency": 1.0, "retrieval_timestamp": "2026-01-01T00:00:00Z", "schema_version": 1, "score": .8, "source_id": "repo"}],
            "task_id": "golden-task",
        }
        first = self._run(GoldenAdapter())
        second = self._run(GoldenAdapter())
        self.assertEqual(first, expected)
        self.assertEqual(first, second)

    def test_source_content_change_changes_golden_identity(self):
        first = self._run(GoldenAdapter())
        changed = self._run(GoldenAdapter("Error: missing credentials"))
        self.assertNotEqual(first["package_id"], changed["package_id"])
        self.assertNotEqual(first["compressed_brief"], changed["compressed_brief"])

    def test_volatile_retrieval_timestamp_does_not_change_identity(self):
        first = self._run(GoldenAdapter(timestamp="2026-01-01T00:00:00Z"))
        second = self._run(GoldenAdapter(timestamp="2026-01-02T00:00:00Z"))
        self.assertEqual(first["package_id"], second["package_id"])
        self.assertNotEqual(first["selected_chunks"][0]["retrieval_timestamp"], second["selected_chunks"][0]["retrieval_timestamp"])


if __name__ == "__main__":
    unittest.main()
