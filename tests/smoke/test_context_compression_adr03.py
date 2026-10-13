import unittest

from qwen3_coder_next.context_compression import CONFIDENCE_METHOD_ID, ContextCompressionPipeline, ContextRequest, CompressionConfig, ContextRetriever, EvidenceChunk, EvidenceSummarizer, SourceSpec, policy_confidence
from qwen3_coder_next.context_compression.summarizer import SummaryClaim


class ContextCompressionAdr03Tests(unittest.TestCase):
    def test_frozen_confidence_policy_table(self):
        self.assertEqual(CONFIDENCE_METHOD_ID, "evidence-support-v1")
        self.assertEqual(policy_confidence("repository", evidence_kind="direct"), .95)
        self.assertEqual(policy_confidence("repository", evidence_kind="normalized"), .90)
        self.assertIsNone(policy_confidence("repository", evidence_kind="inference"))
        self.assertEqual(policy_confidence("graph", evidence_kind="direct"), .95)
        self.assertEqual(policy_confidence("graph", evidence_kind="one-hop"), .85)
        self.assertIsNone(policy_confidence("graph", evidence_kind="multi-hop"))
        self.assertEqual(policy_confidence("memory", memory_label="high"), .90)
        self.assertEqual(policy_confidence("memory", memory_label="medium"), .70)
        self.assertEqual(policy_confidence("memory", memory_label="low"), .40)
        self.assertIsNone(policy_confidence("memory", memory_label="unknown"))

    def test_unsupported_inference_has_distinct_omission_reason(self):
        result = EvidenceSummarizer().summarize(ContextRequest("t", "planner", "fact", 100), (EvidenceChunk("repo", "a", "claim", 1, 1, ("unsupported-inference",), 1, "2026-01-01T00:00:00Z", .95),), CompressionConfig(100, .5, "extractive", .8, .5))
        self.assertEqual(result.claims, ())
        self.assertIn("unsupported_inference", result.omissions[0])

    def test_multi_evidence_claim_uses_weakest_support_and_keeps_refs(self):
        evidence = (EvidenceChunk("repo", "a", "one", 1, 1, ("a",), 1, "2026-01-01T00:00:00Z", .95), EvidenceChunk("repo", "b", "two", 1, 1, ("b",), 1, "2026-01-01T00:00:00Z", .70))
        claim = SummaryClaim.from_evidence("combined", evidence)
        self.assertEqual(claim.confidence, .70)
        self.assertEqual(claim.supporting_refs, (("repo", "a"), ("repo", "b")))
        with self.assertRaises(ValueError):
            SummaryClaim.from_evidence("bad", (evidence[0], EvidenceChunk("repo", "c", "unsupported", 1, 1, ("c",), 1, "2026-01-01T00:00:00Z", None)))

    def test_pipeline_fails_when_no_eligible_claims_remain(self):
        class Adapter:
            source_type = "fixture"
            def retrieve(self, request, source):
                return (EvidenceChunk("repo", "a", "unsupported", 1, 1, ("unsupported-inference",), 1, "2026-01-01T00:00:00Z", None),)
        result = ContextCompressionPipeline(ContextRetriever((Adapter(),))).run({"task_id": "t", "agent_role": "planner", "intent": "unsupported", "token_budget": 100, "seed_sources": ("repo",), "freshness_window": 0}, (SourceSpec("repo", "fixture", "fp"),), CompressionConfig(100, .5, "extractive", .8, .5))
        self.assertEqual(result.status, "failure")
        self.assertEqual(result.failure_reason, "no_eligible_claims")


if __name__ == "__main__":
    unittest.main()
