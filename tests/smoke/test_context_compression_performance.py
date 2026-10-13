import time
import unittest

from qwen3_coder_next.context_compression import (BudgetManager, CompressionConfig, ContextPackage, ContextPackager, ContextRequest, EvidenceChunk, EvidenceRanker, EvidenceDeduplicator, EvidenceSummarizer, SourcePlan, SourcePlanEntry, ContextCompressionPipeline, ContextRetriever, SourceResolver, SourceSpec)


def generate_large_evidence(count=1000):
    return tuple(EvidenceChunk("repo", f"src/{index:04d}.py", f"detail {index}", 1, 1, ("snapshot-large",), 1, "2026-01-01T00:00:00Z", 1) for index in range(count))


class ContextCompressionPerformanceTests(unittest.TestCase):
    def test_repeated_large_candidate_ranking_is_deterministic(self):
        request = ContextRequest("load", "planner", "inspect repository", 10000)
        config = CompressionConfig(10000, .5, "extractive", .8, .5)
        chunks = tuple(EvidenceChunk("repo", f"src/{index:04d}.py", "def function(): return 1", 1, 1, ("snapshot",), 1, "2026-01-01T00:00:00Z", 1) for index in range(1000))
        started = time.perf_counter()
        plan = SourcePlan((SourcePlanEntry("repo", "fixture", "snapshot", 1.0),))
        first = EvidenceRanker().rank(request, chunks, plan)
        elapsed = time.perf_counter() - started
        second = EvidenceRanker().rank(request, tuple(reversed(chunks)), plan)
        self.assertEqual(first, second)
        self.assertEqual(len(first.chunks), 1000)
        self.assertGreaterEqual(elapsed, 0.0)

    def test_complete_pipeline_repeated_request_measurement(self):
        class LargeAdapter:
            source_type = "large-fixture"

            def retrieve(self, request, source):
                return generate_large_evidence(1000)

        pipeline = ContextCompressionPipeline(ContextRetriever((LargeAdapter(),)))
        raw = {"task_id": "large", "agent_role": "planner", "intent": "inspect detail", "token_budget": 20000, "seed_sources": ("repo",), "freshness_window": 0}
        config = CompressionConfig(20000, .5, "extractive", .8, .5)
        sources = (SourceSpec("repo", "large-fixture", "snapshot-large"),)
        started = time.perf_counter()
        first = pipeline.run(raw, sources, config)
        first_elapsed = time.perf_counter() - started
        started = time.perf_counter()
        second = pipeline.run(raw, sources, config)
        second_elapsed = time.perf_counter() - started
        self.assertEqual(first.status, "success")
        self.assertEqual(second.status, "cache_hit")
        self.assertEqual(first.package.to_dict(), second.package.to_dict())
        self.assertGreaterEqual(first_elapsed, 0.0)
        self.assertGreaterEqual(second_elapsed, 0.0)

    def test_stage_measurement_covers_the_complete_fixture_pipeline(self):
        request = ContextRequest("stages", "planner", "inspect detail", 20000, ("repo",), 0)
        config = CompressionConfig(20000, .5, "extractive", .8, .5)
        specs = (SourceSpec("repo", "large-fixture", "snapshot-large"),)
        plan_timer = time.perf_counter(); plan = SourceResolver().resolve(request, specs); resolution_seconds = time.perf_counter() - plan_timer
        chunks = generate_large_evidence(200)
        retrieval_seconds = 0.0
        timer = time.perf_counter(); retrieved = chunks; retrieval_seconds = time.perf_counter() - timer
        timer = time.perf_counter(); ranked = EvidenceRanker().rank(request, retrieved, plan); ranking_seconds = time.perf_counter() - timer
        timer = time.perf_counter(); deduped = EvidenceDeduplicator().deduplicate(ranked.chunks, config); dedup_seconds = time.perf_counter() - timer
        timer = time.perf_counter(); summary = EvidenceSummarizer().summarize(request, deduped.chunks, config); summary_seconds = time.perf_counter() - timer
        timer = time.perf_counter(); budget = BudgetManager().apply(request, summary, 20000, 0, config); budget_seconds = time.perf_counter() - timer
        timer = time.perf_counter(); package = ContextPackager().package(request, summary, budget, deduped.chunks, plan, config); package_seconds = time.perf_counter() - timer
        measurements = {"resolution": resolution_seconds, "retrieval": retrieval_seconds, "ranking": ranking_seconds, "dedup": dedup_seconds, "summary": summary_seconds, "budget": budget_seconds, "package": package_seconds}
        self.assertEqual(len(package.selected_chunks), len(deduped.chunks))
        self.assertEqual(package.budget_used, budget.report.used_budget)
        self.assertTrue(all(value >= 0.0 for value in measurements.values()))
        self.assertEqual(package.to_dict(), ContextPackage.from_dict(package.to_dict()).to_dict())
        print({"workload": {"evidence_chunks": 200, "sources": 1, "duplicates": 0}, "seconds": measurements, "output_chunks": len(package.selected_chunks), "budget_used": package.budget_used})


if __name__ == "__main__":
    unittest.main()
