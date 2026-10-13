"""Qdrant retrieval and indexing boundary for Part 11."""
from __future__ import annotations

import hashlib
import math
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Protocol

from qdrant_client import QdrantClient, models

from qwen3_coder_next.context_compression.metadata import CONFIDENCE_METHOD_ID, validate_retrieval_timestamp
from qwen3_coder_next.context_compression.schemas import ContextRequest, EvidenceChunk
from qwen3_coder_next.context_compression.source_resolver import SourcePlanEntry

QDRANT_COLLECTION = "qwen3_coder_context_v1"
QDRANT_SCHEMA_VERSION = 1
EMBEDDING_MODEL_ID = "Qwen/Qwen3-Embedding-0.6B"
EMBEDDING_MODEL_REVISION = "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
EMBEDDING_DIMENSIONS = 1024
EMBEDDING_PREPROCESSING_VERSION = "qwen3-query-document-v1"


class EmbeddingProvider(Protocol):
    model_id: str
    model_revision: str
    dimensions: int

    def embed_query(self, text: str) -> list[float]: ...
    def embed_document(self, text: str) -> list[float]: ...


class QdrantError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class QdrantConfig:
    mode: str = "local"
    path: str | None = None
    url: str | None = None
    api_key: str | None = None
    collection_name: str = QDRANT_COLLECTION
    timeout_seconds: float = 5.0
    max_retries: int = 2
    model_id: str = EMBEDDING_MODEL_ID
    model_revision: str = EMBEDDING_MODEL_REVISION
    model_cache: str | None = None

    def __post_init__(self) -> None:
        if self.mode not in {"local", "server"}:
            raise ValueError("mode must be local or server.")
        if self.mode == "local" and (not isinstance(self.path, str) or not self.path.strip()):
            raise ValueError("local mode requires a persistent path.")
        if self.mode == "server" and (not isinstance(self.url, str) or not self.url.strip()):
            raise ValueError("server mode requires an explicit URL.")
        if not isinstance(self.collection_name, str) or not self.collection_name.strip():
            raise ValueError("collection_name must be non-empty.")
        if not isinstance(self.timeout_seconds, (int, float)) or not math.isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be finite and positive.")
        if not isinstance(self.max_retries, int) or isinstance(self.max_retries, bool) or not 0 <= self.max_retries <= 2:
            raise ValueError("max_retries must be between 0 and 2.")
        if self.model_id != EMBEDDING_MODEL_ID or self.model_revision != EMBEDDING_MODEL_REVISION:
            raise ValueError("only the frozen embedding contract is supported.")


def normalize_text(text: str, *, query: bool) -> str:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("embedding text must be non-empty.")
    value = " ".join(text.split())
    return f"Instruct: Given a code repository, retrieve relevant evidence\nQuery: {value}" if query else value


def validate_vector(vector: Iterable[float], dimensions: int = EMBEDDING_DIMENSIONS) -> list[float]:
    values = [float(item) for item in vector]
    if len(values) != dimensions or any(not math.isfinite(item) for item in values):
        raise ValueError("embedding vector has invalid dimensions or non-finite values.")
    norm = math.sqrt(sum(item * item for item in values))
    if norm == 0:
        raise ValueError("embedding vector cannot be zero.")
    return [item / norm for item in values]


def point_id(source_id: str, location: str, fingerprint: str) -> str:
    raw = "\x1f".join((source_id.strip(), location.strip(), fingerprint.strip()))
    if not all(isinstance(item, str) and item.strip() for item in (source_id, location, fingerprint)):
        raise ValueError("point identity fields must be non-empty.")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
    return str(uuid.UUID(hex=digest))


class SentenceTransformerEmbedder:
    """Lazy, pinned local model wrapper; weights load only on first embedding."""

    model_id = EMBEDDING_MODEL_ID
    model_revision = EMBEDDING_MODEL_REVISION
    dimensions = EMBEDDING_DIMENSIONS

    def __init__(self, cache_folder: str | None = None) -> None:
        self._cache_folder = cache_folder
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_id, revision=self.model_revision, cache_folder=self._cache_folder)
        return self._model

    def embed_query(self, text: str) -> list[float]:
        return validate_vector(self._load().encode(normalize_text(text, query=True), normalize_embeddings=True).tolist())

    def embed_document(self, text: str) -> list[float]:
        return validate_vector(self._load().encode(normalize_text(text, query=False), normalize_embeddings=True).tolist())


class QdrantStore:
    def __init__(self, config: QdrantConfig, *, client: QdrantClient | None = None) -> None:
        self.config = config
        self._client = client or (QdrantClient(path=config.path, timeout=config.timeout_seconds) if config.mode == "local" else QdrantClient(url=config.url, api_key=config.api_key, timeout=config.timeout_seconds))

    def close(self) -> None:
        self._client.close()

    def ensure_collection(self) -> None:
        try:
            if self._client.collection_exists(self.config.collection_name):
                info = self._client.get_collection(self.config.collection_name)
                vectors = info.config.params.vectors
                size = vectors.size if hasattr(vectors, "size") else None
                distance = vectors.distance if hasattr(vectors, "distance") else None
                if size != EMBEDDING_DIMENSIONS or distance != models.Distance.COSINE:
                    raise QdrantError("existing collection has incompatible vector configuration.")
                return
            self._client.create_collection(self.config.collection_name, vectors_config=models.VectorParams(size=EMBEDDING_DIMENSIONS, distance=models.Distance.COSINE))
        except QdrantError:
            raise
        except Exception as exc:
            raise QdrantError(f"collection initialization failed: {type(exc).__name__}") from exc

    def upsert(self, chunks: Iterable[EvidenceChunk], embedder: EmbeddingProvider) -> None:
        self.ensure_collection()
        points = []
        for chunk in chunks:
            vector = validate_vector(embedder.embed_document(chunk.excerpt), embedder.dimensions)
            points.append(models.PointStruct(id=point_id(chunk.source_id, chunk.location, next((item for item in chunk.provenance if item), "fingerprint")), vector=vector, payload={"schema_version": QDRANT_SCHEMA_VERSION, "source_id": chunk.source_id, "source_type": "qdrant", "location": chunk.location, "text": chunk.excerpt, "fingerprint": next((item for item in chunk.provenance if item), ""), "retrieval_timestamp": chunk.retrieval_timestamp, "confidence": chunk.confidence, "confidence_method_id": chunk.confidence_method_id, "provenance": list(chunk.provenance)}))
        if points:
            self._client.upsert(self.config.collection_name, points=points, wait=True)

    def delete(self, source_id: str, locations: Iterable[str], fingerprint: str) -> None:
        self.ensure_collection()
        ids = [point_id(source_id, location, fingerprint) for location in locations]
        if ids:
            self._client.delete(self.config.collection_name, points_selector=models.PointIdsList(points=ids), wait=True)

    def query(self, request: ContextRequest, source: SourcePlanEntry, embedder: EmbeddingProvider, *, limit: int = 10) -> tuple[EvidenceChunk, ...]:
        self.ensure_collection()
        vector = validate_vector(embedder.embed_query(request.intent), embedder.dimensions)
        query_filter = models.Filter(must=[models.FieldCondition(key="source_id", match=models.MatchValue(value=source.source_id))])
        results = self._client.query_points(self.config.collection_name, query=vector, query_filter=query_filter, limit=limit, with_payload=True).points
        retrieved_at = datetime.now(UTC).isoformat()
        output = []
        for result in results:
            payload = result.payload or {}
            if payload.get("schema_version") != QDRANT_SCHEMA_VERSION or not all(isinstance(payload.get(key), str) and payload[key] for key in ("source_id", "location", "text", "fingerprint")):
                raise QdrantError("malformed Qdrant payload.")
            if payload["fingerprint"] != source.fingerprint:
                continue
            timestamp = validate_retrieval_timestamp(payload.get("retrieval_timestamp") or retrieved_at)
            confidence = payload.get("confidence")
            if confidence is None:
                raise QdrantError("Qdrant payload lacks supported confidence metadata.")
            output.append(EvidenceChunk(payload["source_id"], payload["location"], payload["text"], max(0.0, min(1.0, float(result.score))), 1.0, tuple(payload.get("provenance", ())), retrieval_timestamp=timestamp, confidence=float(confidence), confidence_method_id=payload.get("confidence_method_id") or CONFIDENCE_METHOD_ID))
        return tuple(output)


class QdrantRetrievalAdapter:
    source_type = "qdrant"

    def __init__(self, store: QdrantStore, embedder: EmbeddingProvider, *, limit: int = 10) -> None:
        self._store = store
        self._embedder = embedder
        self._limit = limit

    def retrieve(self, request: ContextRequest, source: SourcePlanEntry) -> tuple[EvidenceChunk, ...]:
        last_error = None
        for attempt in range(self._store.config.max_retries + 1):
            try:
                return self._store.query(request, source, self._embedder, limit=self._limit)
            except QdrantError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt >= self._store.config.max_retries:
                    break
                time.sleep(0.05 * (attempt + 1))
        raise QdrantError(f"qdrant retrieval failed: {type(last_error).__name__}") from last_error


__all__ = ["EMBEDDING_DIMENSIONS", "EMBEDDING_MODEL_ID", "EMBEDDING_MODEL_REVISION", "QDRANT_COLLECTION", "QDRANT_SCHEMA_VERSION", "QdrantConfig", "QdrantError", "QdrantRetrievalAdapter", "QdrantStore", "SentenceTransformerEmbedder", "normalize_text", "point_id", "validate_vector"]
