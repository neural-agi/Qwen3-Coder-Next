"""Provenance-only evidence rehydration for supported source adapters."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC

from qwen3_coder_next.context_compression.schemas import ContextPackage, EvidenceChunk
from qwen3_coder_next.context_compression.source_resolver import SourcePlan
from qwen3_coder_next.context_compression.metadata import policy_confidence, validate_confidence, validate_retrieval_timestamp
from qwen3_coder_next.graph import GraphStore
from qwen3_coder_next.memory import MemoryItem, ProjectMemoryStore, SessionMemoryStore
from qwen3_coder_next.repo_intelligence.schemas import RepoSnapshot


class ContextRehydrator:
    def rehydrate(self, package: ContextPackage, source_plan: SourcePlan, adapters: Mapping[str, Callable[[str], EvidenceChunk]]) -> tuple[EvidenceChunk, ...]:
        if not isinstance(package, ContextPackage) or not isinstance(source_plan, SourcePlan) or not isinstance(adapters, Mapping):
            raise ValueError("invalid rehydration inputs.")
        fingerprints = {entry.source_id: entry.fingerprint for entry in source_plan.entries}
        expected = {(chunk.source_id, chunk.location): chunk for chunk in package.selected_chunks}
        restored: list[EvidenceChunk] = []
        for source_id, locations in package.provenance_map:
            adapter = adapters.get(source_id)
            if adapter is None or source_id not in fingerprints:
                raise ValueError("source adapter or fingerprint is missing.")
            for location in locations:
                chunk = adapter(location)
                if not isinstance(chunk, EvidenceChunk) or chunk.source_id != source_id or chunk.location != location or fingerprints[source_id] not in chunk.provenance:
                    raise ValueError("rehydrated evidence does not match provenance.")
                original = expected.get((source_id, location))
                if original is None or chunk.excerpt != original.excerpt or chunk.retrieval_timestamp != original.retrieval_timestamp or chunk.confidence != original.confidence:
                    raise ValueError("rehydrated evidence does not match the packaged evidence identity.")
                restored.append(chunk)
        if len(restored) != len(package.selected_chunks) or {(item.source_id, item.location) for item in restored} != set(expected):
            raise ValueError("rehydrated evidence set is incomplete or contains unexpected records.")
        return tuple(sorted(restored, key=lambda item: (item.source_id, item.location, item.excerpt)))


class RepositoryEvidenceRehydrator:
    """Resolve repository summary references against one immutable snapshot."""

    def __init__(self, snapshot: RepoSnapshot, source_id: str, *, retrieval_timestamp: str, confidence: float) -> None:
        if not isinstance(snapshot, RepoSnapshot) or not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("snapshot and source_id are required.")
        self._snapshot = snapshot
        self._source_id = source_id.strip()
        self._timestamp = validate_retrieval_timestamp(retrieval_timestamp)
        self._confidence = validate_confidence(confidence, source_type="repository_snapshot")
        if self._confidence != policy_confidence("repository"):
            raise ValueError("repository rehydration confidence does not match policy.")

    def __call__(self, location: str) -> EvidenceChunk:
        matches = [item for item in self._snapshot.summaries if item.target_path == location]
        if len(matches) != 1:
            raise ValueError("repository location is missing or ambiguous.")
        item = matches[0]
        return EvidenceChunk(self._source_id, location, item.summary, 1.0, 1.0, (self._snapshot.content_hash, self._snapshot.snapshot_id), retrieval_timestamp=self._timestamp, confidence=self._confidence)


class GraphEvidenceRehydrator:
    """Resolve node/file and edge references against the published graph snapshot."""

    def __init__(self, store: GraphStore, repository_id: str, source_id: str, *, retrieval_timestamp: str, confidence: float) -> None:
        if not isinstance(store, GraphStore):
            raise ValueError("store must be a GraphStore.")
        self._store = store
        self._repository_id = repository_id
        self._source_id = source_id
        self._timestamp = validate_retrieval_timestamp(retrieval_timestamp)
        self._confidence = validate_confidence(confidence, source_type="graph_snapshot")
        if self._confidence != policy_confidence("graph"):
            raise ValueError("graph rehydration confidence does not match policy.")

    def __call__(self, location: str) -> EvidenceChunk:
        try:
            snapshot = self._store.load_current(self._repository_id)
        except (FileNotFoundError, ValueError) as exc:
            raise ValueError("graph snapshot is missing or does not belong to the requested repository.") from exc
        nodes = [item for item in snapshot.nodes if item.file_path == location]
        edges = [item for item in snapshot.edges if item.edge_id == location]
        if len(nodes) + len(edges) != 1:
            raise ValueError("graph reference is missing or ambiguous.")
        if nodes:
            item = nodes[0]
            excerpt = item.qualified_name
            confidence = self._confidence
            provenance = (snapshot.snapshot_id, *item.provenance)
        else:
            item = edges[0]
            excerpt = f"{item.kind.value}:{item.from_node}->{item.to_node}"
            confidence = self._confidence
            provenance = (snapshot.snapshot_id, *item.provenance)
        return EvidenceChunk(self._source_id, location, excerpt, 1.0, 1.0, provenance, retrieval_timestamp=self._timestamp, confidence=confidence)


class MemoryEvidenceRehydrator:
    """Resolve memory IDs/references within one owned session or project state."""

    def __init__(self, store: SessionMemoryStore | ProjectMemoryStore, owner_id: str, source_id: str, fingerprint: str, *, confidence: float) -> None:
        if not isinstance(store, (SessionMemoryStore, ProjectMemoryStore)) or not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("memory store and owner_id are required.")
        self._store = store
        self._owner_id = owner_id.strip()
        self._source_id = source_id
        self._fingerprint = fingerprint
        self._confidence = validate_confidence(confidence, source_type="memory")

    def __call__(self, location: str) -> EvidenceChunk:
        state = self._store.get_session_state(self._owner_id) if isinstance(self._store, SessionMemoryStore) else self._store.get_project_state(self._owner_id)
        items = [item for item in state.memory_items if item.memory_id == location or location in item.references]
        if len(items) != 1:
            raise ValueError("memory reference is missing or ambiguous.")
        item: MemoryItem = items[0]
        timestamp = item.timestamp.astimezone(UTC).isoformat()
        expected = policy_confidence("memory", memory_label=item.confidence)
        if expected is None or self._confidence != expected:
            raise ValueError("memory rehydration confidence does not match the source label policy.")
        return EvidenceChunk(self._source_id, location, item.content, 1.0, 1.0, (self._fingerprint, item.memory_id, timestamp), retrieval_timestamp=timestamp, confidence=self._confidence)


__all__ = ["ContextRehydrator", "RepositoryEvidenceRehydrator", "GraphEvidenceRehydrator", "MemoryEvidenceRehydrator"]
