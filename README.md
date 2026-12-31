<div align="center">

# Qwen3CoderNext

A local-first coding-agent framework with explicit contracts for repository analysis, context compression, controlled tooling, and coordination.

[![Status](https://img.shields.io/badge/status-in%20development-yellow)](#development-status)
[![Python](https://img.shields.io/badge/python-3.13%2B-3776AB)](pyproject.toml)
[![Recorded tests](https://img.shields.io/badge/historical-408%20passed%20%2F%203%20skipped-brightgreen)](#installation-and-verification)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

</div>

## Development status

**Current development: Part 12, Phase 1 is implemented.** Next: task registry,
leases, and dependency tracking. Complete autonomous and multi-agent workflows
remain in development.

Part 11 has an implemented compression subsystem and locally tested integrations.
Full release acceptance remains **NO-GO**: the pinned embedding model has not been
loaded and verified because its weights were unavailable during validation.

## What is implemented today

This table is the project status summary. Component implementation does not imply
that the complete agent workflow is wired, verified, or ready for production.

| Component | Implemented scope | Verification and boundary |
| --- | --- | --- |
| Foundation and runtime | Contracts, settings, logging, state, artifacts, bootstrap, executor and orchestrator boundaries | Subsystem tests; complete autonomous execution remains unfinished |
| Model gateway | Provider abstraction and stub adapter | No verified production task-model inference is claimed |
| Local tooling | Workspace resolution, reads, writes, patches, diffs, commands, artifact registry and audit | Local tests; host process privileges still apply |
| Planning and research | Normalization, decomposition, dependencies, validation, evidence and handoffs | Deterministic tests and runtime handoff coverage |
| Memory | Working memory, session/project stores, retrieval and context-package persistence | Persistence/restart tests; separate from execution checkpoints |
| Quality, evaluation and recovery | Reports, policies, classification, bounded recovery and checkpoint adapter | Scenario/replay coverage; no universal rollback guarantee |
| Repository Intelligence | Scanning, classification, summaries, manifests, refresh and queries | Local fixture integration tests |
| Code Intelligence Graph | Parsing, normalization, snapshots, traversal, reconciliation, export and repository bridge | Graph and repository integration tests |
| Context Compression | Retrieval, ranking, exact deduplication, extraction, budgets, provenance, cache and concrete rehydration | Component/pipeline tests; fingerprint and active budget validation |
| LangGraph/SQLite | Thin compression wrapper and versioned execution checkpoints | Local interruption, restart and isolation coverage |
| Qdrant | Indexing/retrieval, persistent local storage and configurable server mode | Real local backend tests; pinned-model and production-server verification incomplete |
| Telemetry | Metadata-only events and structured Python logging | Sink/pipeline tests; no verified external dashboard destination |
| Coordination | Versioned contracts, append-only in-process history and deterministic reducer/replay | Part 12 Phase 1 tests; registry, leases and scheduling next |

## Installation and verification

Requires **Python 3.13+** and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/neural-agi/Qwen3-Coder-Next.git
cd Qwen3-Coder-Next
uv sync --locked
```

Synchronization includes native/model libraries and can take time. Ordinary test
collection does not download embedding-model weights.

Run the regression suite using the synchronized environment:

```bash
uv run --no-sync python -m unittest discover -s tests -q
python -m compileall -q src tests
git diff --check
```

**Historical full-suite validation: 411 tests run, 408 passed, 3 skipped,
zero failures.** This is the last recorded full-suite result, not a fresh run
for this README update. Skipped opt-in checks are not evidence of success.

Focused context-compression tests:

```bash
uv run --no-sync python -m unittest discover -s tests -p "test_context_compression*.py" -q
```

The model-backed test is opt-in. When weights are available, enable it explicitly
in PowerShell:

```powershell
$env:RUN_QDRANT_MODEL_TESTS = "1"
uv run --no-sync python -m unittest tests.smoke.test_context_compression_qdrant.QdrantTests.test_pinned_model_dimensions_and_normalization -q
```

The frozen model is `Qwen/Qwen3-Embedding-0.6B`, revision
`97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, with 1,024-dimensional,
L2-normalized embeddings and cosine similarity. Actual model output remains
unverified. Deterministic-vector backend tests do not replace that test.

## Architecture

The compression pipeline composes existing domain components:

```text
Request normalization -> Source resolution -> Retrieval -> Ranking / exact dedup
    -> Extractive summarization -> Budget enforcement -> Packaging -> Cache

LangGraph/SQLite wrapper -> Independently callable compression pipeline
Repository snapshot -> RepositoryGraphService -> Graph snapshot / publication
```

These arrows describe implemented call boundaries. Connecting all components into
an autonomous multi-agent workflow is planned and is not represented by them.
Session/project package persistence and source rehydration are separate APIs.
Part 12 event history remains distinct from LangGraph execution checkpoints.

Important source contracts:

- Repository and graph adapters require explicit validated retrieval timestamps
  from the retrieval caller. Snapshot creation/publication time is not retrieval time.
- Frozen `evidence-support-v1` confidence values are engineering support scores,
  not calibrated probabilities, ranking scores or vector similarity.
- Provenance, source IDs, locations and fingerprints support concrete rehydration.
  Missing or changed backing records can cause explicit rejection.
- Budgets use a documented deterministic estimator, not exact model-token counts.

Selected source directories:

```text
src/qwen3_coder_next/
  runtime/              # Runtime context and orchestrator boundaries
  adapters/             # Model-gateway abstraction and adapters
  local_tooling/        # Workspace checks, filesystem, commands and audit
  planning/             # Decomposition, dependencies and validation
  research/             # Evidence collection and handoffs
  memory/               # Working, session and project memory
  repo_intelligence/    # Repository snapshots, summaries and queries
  parsers/              # Parser adapters
  extractors/           # Graph relation normalization
  graph/                # Storage, traversal, reconciliation and export
  context_compression/  # Pipeline, metadata, persistence, LangGraph and Qdrant
  coordination/         # Part 12 contracts, events and reducer
  quality/              # Testing and review contracts
  evaluation/           # Evaluation policies and reports
  recovery/             # Bounded recovery infrastructure
tests/                  # Smoke, unit and integration tests
documents/              # Architecture, decisions, roadmap and handoff
```

## Current limitations

Workspace resolution and tooling validate paths against the configured repository
boundary. These are application checks, not an OS sandbox. Commands run with the
host process's permissions, and their effects are not universally reversible.

Local-first operation provides local storage and execution options; it does not
guarantee privacy for every configuration. Remote providers, Qdrant servers and
other services have their own data boundaries and policies. Review what is sent,
stored and logged before enabling them. Local Qdrant payloads contain bounded
source chunks; checkpoint and memory files are persistent application data.

Compression uses deterministic extraction rather than general semantic summarization.
Part 12's event store is in-process; production durability and complete coordination
lifecycles are not established by Phase 1 coverage.

**Future workflow example:** request a repository change, construct a plan, gather
context, execute controlled edits and tests, review artifacts, and request human
approval. This describes intended end-to-end behavior, not an available promise.

## Roadmap and documentation

Next: **Part 12 task registry, leases, and dependency tracking**. Routing,
arbitration, coordination LangGraph integration and complete agent workflows follow.

- [Progress](documents/progress.md) and [session handoff](documents/session_handoff.md)
- [Architecture](documents/architecture.md) and [roadmap](documents/roadmap.md)
- [Coordination foundation](documents/coordination.md)
- [Part 11 integration decisions and evidence](documents/decisions/part11_integration_decisions.md)
- [Canonical roadmap PDFs](documents/roadmap_pdfs/)

Approved ADR-05 p95 targets are 2 seconds for 10,000 retrieved chunks, 50 milliseconds
for warm-cache requests, and 5 seconds for a 5,000-file repository fixture.
Historical output includes a 0.1530-second **ranking-only** measurement and a
0.0001129-second warm-cache measurement, each over 30 runs. The former does not
establish full compression latency. The repository benchmark is opt-in; the
decision record contains no numeric result for it. Embedding and remote Qdrant
latency are separate measurements. Earlier investigation sections in that record
describe historical blockers; later implementation evidence supersedes them.

## Contributing and license

Read [CONTRIBUTING.md](CONTRIBUTING.md) and the
[coding standards](documents/coding_standards.md) before changing public contracts.
Keep changes scoped, preserve existing work, and add tests for behavior changes.
Report validation results and unresolved integrations explicitly.

Licensed under the [MIT License](LICENSE).
