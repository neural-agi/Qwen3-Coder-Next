"""LangGraph checkpoint boundary for the deterministic context pipeline."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from qwen3_coder_next.context_compression.pipeline import ContextCompressionPipeline
from qwen3_coder_next.context_compression.request_normalizer import ContextRequestNormalizer
from qwen3_coder_next.context_compression.schemas import CompressionConfig, ContextRequest
from qwen3_coder_next.context_compression.source_resolver import SourceSpec


GRAPH_STATE_SCHEMA_VERSION = 1


class UnsupportedGraphStateVersion(ValueError):
    """Raised when a checkpoint state cannot be safely interpreted."""


class ContextGraphState(TypedDict, total=False):
    state_schema_version: int
    thread_id: str
    normalized_request: dict[str, object]
    sources: tuple[dict[str, object], ...]
    config: dict[str, object]
    reserved_budget: int
    policy_version: str
    source_plan: tuple[dict[str, object], ...]
    evidence_references: tuple[tuple[str, str], ...]
    ranking_count: int
    summary_claim_count: int
    omissions: tuple[str, ...]
    budget_report: dict[str, object]
    package_id: str
    package_provenance: tuple[tuple[str, tuple[str, ...]], ...]
    package_budget_used: int
    terminal_status: str
    terminal_error: str


def validate_graph_state(state: object) -> ContextGraphState:
    if not isinstance(state, dict):
        raise ValueError("graph state must be a mapping.")
    version = state.get("state_schema_version", GRAPH_STATE_SCHEMA_VERSION)
    if version != GRAPH_STATE_SCHEMA_VERSION:
        raise UnsupportedGraphStateVersion(f"unsupported graph state schema version: {version!r}")
    thread_id = state.get("thread_id")
    if not isinstance(thread_id, str) or not thread_id.strip():
        raise ValueError("graph state requires a non-empty thread_id.")
    normalized = dict(state)
    for key in ("sources", "omissions", "evidence_references"):
        if key in normalized:
            normalized[key] = tuple(normalized[key])
    if "package_provenance" in normalized:
        normalized["package_provenance"] = tuple((source, tuple(locations)) for source, locations in normalized["package_provenance"])
    return normalized  # type: ignore[return-value]


def _source_dict(source: SourceSpec) -> dict[str, object]:
    return {"source_id": source.source_id, "source_type": source.source_type, "fingerprint": source.fingerprint, "available": source.available, "freshness_window": source.freshness_window}


def _initial_state(thread_id: str, raw_request: object, sources: tuple[SourceSpec, ...], config: CompressionConfig, reserved_budget: int, policy_version: str) -> ContextGraphState:
    if not isinstance(thread_id, str) or not thread_id.strip():
        raise ValueError("thread_id must be non-empty text.")
    if not isinstance(config, CompressionConfig):
        raise ValueError("config must be a CompressionConfig.")
    request = ContextRequestNormalizer().normalize(raw_request)
    return {"state_schema_version": GRAPH_STATE_SCHEMA_VERSION, "thread_id": thread_id.strip(), "normalized_request": request.to_dict(), "sources": tuple(_source_dict(item) for item in sources), "config": config.to_dict(), "reserved_budget": reserved_budget, "policy_version": policy_version, "terminal_status": "pending", "terminal_error": ""}


class LangGraphContextRunner:
    """Run the existing pipeline under a SQLite-backed LangGraph checkpoint."""

    def __init__(self, pipeline: ContextCompressionPipeline, checkpoint_path: str) -> None:
        if not isinstance(pipeline, ContextCompressionPipeline):
            raise ValueError("pipeline must be a ContextCompressionPipeline.")
        if not isinstance(checkpoint_path, str) or not checkpoint_path.strip():
            raise ValueError("checkpoint_path must be non-empty text.")
        self._pipeline = pipeline
        self._checkpoint_path = checkpoint_path

    @contextmanager
    def _app(self, *, interrupt_before: tuple[str, ...] = ()) -> Iterator[object]:
        with SqliteSaver.from_conn_string(self._checkpoint_path) as saver:
            saver.setup()
            graph = StateGraph(ContextGraphState)
            graph.add_node("execute_pipeline", self._execute_pipeline)
            graph.add_edge(START, "execute_pipeline")
            graph.add_edge("execute_pipeline", END)
            yield graph.compile(checkpointer=saver, interrupt_before=list(interrupt_before))

    def run(self, thread_id: str, raw_request: object, sources: tuple[SourceSpec, ...], config: CompressionConfig, reserved_budget: int = 0, *, policy_version: str = "extractive-default-v1", interrupt_before: bool = False) -> ContextGraphState:
        initial = _initial_state(thread_id, raw_request, tuple(sources), config, reserved_budget, policy_version)
        with self._app(interrupt_before=("execute_pipeline",) if interrupt_before else ()) as app:
            result = app.invoke(initial, {"configurable": {"thread_id": thread_id}})
            return validate_graph_state(result)

    def resume(self, thread_id: str) -> ContextGraphState:
        config = {"configurable": {"thread_id": thread_id}}
        with self._app() as app:
            current = app.get_state(config)
            if current is None or not current.values:
                raise ValueError("checkpoint state was not found.")
            state = validate_graph_state(dict(current.values))
            if state.get("terminal_status") in {"success", "failure", "infeasible", "cache_hit"}:
                return state
            return validate_graph_state(app.invoke(None, config))

    def state(self, thread_id: str) -> ContextGraphState:
        with self._app() as app:
            current = app.get_state({"configurable": {"thread_id": thread_id}})
            if current is None or not current.values:
                raise ValueError("checkpoint state was not found.")
            return validate_graph_state(dict(current.values))

    def _execute_pipeline(self, state: ContextGraphState) -> ContextGraphState:
        validated = validate_graph_state(state)
        if validated.get("terminal_status") in {"success", "failure", "infeasible", "cache_hit"}:
            return validated
        try:
            request = validated["normalized_request"]
            sources = tuple(SourceSpec(item["source_id"], item["source_type"], item["fingerprint"], item["available"], item["freshness_window"]) for item in validated["sources"])
            config = CompressionConfig.from_dict(validated["config"])
            result = self._pipeline.run(request, sources, config, validated["reserved_budget"], policy_version=validated["policy_version"])
            output: ContextGraphState = {**validated, "terminal_status": result.status, "terminal_error": result.failure_reason}
            if result.package is not None:
                output.update({"package_id": result.package.package_id, "package_provenance": result.package.provenance_map, "package_budget_used": result.package.budget_used, "omissions": result.package.omissions})
            return output
        except Exception as exc:
            return {**validated, "terminal_status": "failure", "terminal_error": f"{type(exc).__name__}: {exc}"}


__all__ = ["ContextGraphState", "GRAPH_STATE_SCHEMA_VERSION", "LangGraphContextRunner", "UnsupportedGraphStateVersion", "validate_graph_state"]
