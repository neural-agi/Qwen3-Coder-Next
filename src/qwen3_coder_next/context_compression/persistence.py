"""Restart-safe context-package persistence through the existing memory stores."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Iterable

from qwen3_coder_next.context_compression.budget import BudgetReport
from qwen3_coder_next.context_compression.schemas import CompressionConfig, ContextPackage, compression_config_fingerprint
from qwen3_coder_next.memory import MemoryItem, MemoryTier, ProjectMemoryStore, SessionMemoryStore


CONTEXT_PACKAGE_PERSISTENCE_SCHEMA_VERSION = 1


class ContextPackagePersistence:
    """Persist validated packages as append-only memory items."""

    def __init__(self, *, session_store: SessionMemoryStore | None = None, project_store: ProjectMemoryStore | None = None) -> None:
        self._session_store = session_store
        self._project_store = project_store

    def save_session(self, session_id: str, package: ContextPackage, report: BudgetReport, config: CompressionConfig, *, source_fingerprints: Iterable[str] = (), policy_version: str = "") -> None:
        if self._session_store is None:
            raise ValueError("session persistence is not configured.")
        self._save(self._session_store, session_id, MemoryTier.SESSION, package, report, config, source_fingerprints, policy_version)

    def save_project(self, project_id: str, package: ContextPackage, report: BudgetReport, config: CompressionConfig, *, source_fingerprints: Iterable[str] = (), policy_version: str = "") -> None:
        if self._project_store is None:
            raise ValueError("project persistence is not configured.")
        self._save(self._project_store, project_id, MemoryTier.PROJECT, package, report, config, source_fingerprints, policy_version)

    def restore_session(self, session_id: str, package_id: str, config: CompressionConfig, *, expected_source_fingerprints: Iterable[str] = ()) -> tuple[ContextPackage, BudgetReport]:
        if self._session_store is None:
            raise ValueError("session persistence is not configured.")
        try:
            state = self._session_store.get_session_state(session_id)
        except Exception as exc:
            raise ValueError("persisted session context state was not found.") from exc
        return self._restore(state, package_id, config, expected_source_fingerprints)

    def restore_project(self, project_id: str, package_id: str, config: CompressionConfig, *, expected_source_fingerprints: Iterable[str] = ()) -> tuple[ContextPackage, BudgetReport]:
        if self._project_store is None:
            raise ValueError("project persistence is not configured.")
        try:
            state = self._project_store.get_project_state(project_id)
        except Exception as exc:
            raise ValueError("persisted project context state was not found.") from exc
        return self._restore(state, package_id, config, expected_source_fingerprints)

    @staticmethod
    def _save(store: object, owner_id: str, tier: MemoryTier, package: ContextPackage, report: BudgetReport, config: CompressionConfig, source_fingerprints: Iterable[str], policy_version: str) -> None:
        if not isinstance(owner_id, str) or not owner_id.strip() or not isinstance(package, ContextPackage) or not isinstance(report, BudgetReport) or not isinstance(config, CompressionConfig):
            raise ValueError("invalid context package persistence input.")
        if report.requested_budget > config.max_tokens or report.used_budget + report.reserved_budget > config.max_tokens or package.budget_used != report.used_budget:
            raise ValueError("context package is not budget-compliant.")
        fingerprints = tuple(sorted(set(source_fingerprints)))
        if any(not isinstance(item, str) or not item.strip() for item in fingerprints):
            raise ValueError("source fingerprints must be non-empty text.")
        payload = {"schema_version": CONTEXT_PACKAGE_PERSISTENCE_SCHEMA_VERSION, "owner_id": owner_id.strip(), "package": package.to_dict(), "budget_report": report.to_dict(), "config_fingerprint": compression_config_fingerprint(config), "source_fingerprints": list(fingerprints), "policy_version": policy_version}
        item = MemoryItem(f"context-package:{package.package_id}", tier, package.task_id, json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True), "context_compression", datetime.fromtimestamp(0, UTC), "known", tuple(sorted({location for _, locations in package.provenance_map for location in locations})))
        if isinstance(store, SessionMemoryStore):
            try:
                existing = store.get_session_state(owner_id).memory_items
            except Exception:
                existing = ()
            if any(existing_item.memory_id == item.memory_id for existing_item in existing):
                return
            store.append_memory_item(owner_id, item)
        elif isinstance(store, ProjectMemoryStore):
            try:
                existing = store.get_project_state(owner_id).memory_items
            except Exception:
                existing = ()
            if any(existing_item.memory_id == item.memory_id for existing_item in existing):
                return
            store.append_memory_item(owner_id, item)
        else:
            raise ValueError("unsupported memory store.")

    @staticmethod
    def _restore(state, package_id: str, config: CompressionConfig, expected_source_fingerprints: Iterable[str]) -> tuple[ContextPackage, BudgetReport]:
        if not isinstance(package_id, str) or not package_id.strip() or not isinstance(config, CompressionConfig):
            raise ValueError("invalid restore input.")
        for item in reversed(state.memory_items):
            if item.memory_id != f"context-package:{package_id}":
                continue
            try:
                payload = json.loads(item.content)
                if payload.get("schema_version") != CONTEXT_PACKAGE_PERSISTENCE_SCHEMA_VERSION:
                    raise ValueError("unsupported context persistence schema.")
                package = ContextPackage.from_dict(payload["package"])
                report = BudgetReport.from_dict(payload["budget_report"])
                if package.package_id != package_id or payload["config_fingerprint"] != compression_config_fingerprint(config):
                    raise ValueError("context package configuration is stale.")
                if report.requested_budget > config.max_tokens or report.used_budget + report.reserved_budget > config.max_tokens or package.budget_used != report.used_budget:
                    raise ValueError("persisted context package exceeds the active budget.")
                expected = tuple(sorted(set(expected_source_fingerprints)))
                if expected and tuple(payload.get("source_fingerprints", ())) != expected:
                    raise ValueError("persisted context source fingerprints are stale.")
                return package, report
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ValueError("persisted context package is corrupt or incompatible.") from exc
        raise ValueError("persisted context package was not found.")


__all__ = ["CONTEXT_PACKAGE_PERSISTENCE_SCHEMA_VERSION", "ContextPackagePersistence"]
