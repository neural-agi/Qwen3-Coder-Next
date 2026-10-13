import tempfile
import unittest
import os
from pathlib import Path

from qwen3_coder_next.context_compression import (
    EMBEDDING_DIMENSIONS,
    QdrantConfig,
    QdrantError,
    QdrantRetrievalAdapter,
    QdrantStore,
    SentenceTransformerEmbedder,
    SourcePlanEntry,
    ContextRequest,
    EvidenceChunk,
    point_id,
    validate_vector,
)


class FakeEmbedder:
    model_id = "Qwen/Qwen3-Embedding-0.6B"
    model_revision = "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
    dimensions = EMBEDDING_DIMENSIONS

    def embed_query(self, text):
        return [1.0] + [0.0] * (self.dimensions - 1)

    def embed_document(self, text):
        return [1.0] + [0.0] * (self.dimensions - 1)


class QdrantTests(unittest.TestCase):
    def test_config_ids_and_vectors_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            config = QdrantConfig(path=str(Path(directory) / "index"))
            self.assertEqual(config.collection_name, "qwen3_coder_context_v1")
            self.assertEqual(point_id("s", "a.py", "fp"), point_id("s", "a.py", "fp"))
            self.assertEqual(len(validate_vector(FakeEmbedder().embed_query("x"))), 1024)
            with self.assertRaises(ValueError):
                QdrantConfig(mode="server")
            with self.assertRaises(ValueError):
                validate_vector([float("nan")])

    def test_local_index_query_update_delete_and_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "index")
            config = QdrantConfig(path=path)
            store = QdrantStore(config)
            embedder = FakeEmbedder()
            chunk = EvidenceChunk("repo", "src/a.py", "alpha", 1, 1, ("fp-1",), retrieval_timestamp="2026-01-01T00:00:00Z", confidence=.95)
            store.upsert((chunk,), embedder)
            source = SourcePlanEntry("repo", "qdrant", "fp-1", 1.0)
            result = QdrantRetrievalAdapter(store, embedder).retrieve(ContextRequest("t", "planner", "alpha", 100, ("repo",)), source)
            self.assertEqual(result[0].excerpt, "alpha")
            store.upsert((chunk,), embedder)
            changed = EvidenceChunk("repo", "src/a.py", "beta", 1, 1, ("fp-2",), retrieval_timestamp="2026-01-01T00:00:00Z", confidence=.95)
            store.upsert((changed,), embedder)
            store.delete("repo", ("src/a.py",), "fp-1")
            store.close()
            reopened = QdrantStore(config)
            self.assertEqual(reopened.config.collection_name, config.collection_name)
            self.assertEqual(QdrantRetrievalAdapter(reopened, embedder).retrieve(ContextRequest("t", "planner", "alpha", 100, ("repo",)), source), ())
            reopened.close()

    @unittest.skipUnless(os.environ.get("RUN_QDRANT_MODEL_TESTS") == "1", "model-backed Qdrant test is opt-in")
    def test_pinned_model_dimensions_and_normalization(self):
        embedder = SentenceTransformerEmbedder()
        vector = embedder.embed_query("find repository configuration")
        self.assertEqual(len(vector), 1024)
        self.assertAlmostEqual(sum(item * item for item in vector) ** 0.5, 1.0, places=5)
        self.assertEqual(len(embedder.embed_document("configuration = true")), 1024)


if __name__ == "__main__":
    unittest.main()
