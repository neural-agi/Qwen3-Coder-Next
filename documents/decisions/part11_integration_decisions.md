# Part 11 Integration Decisions

Status: decision record for the current repository state

This record covers the remaining Part 11 integration boundaries. It does not
implement Part 12, add external services, or change the deterministic context
compression pipeline.

## Verified baseline

- Repository branch: `main`
- HEAD: `a8082daf03ba126cd28b4ddabee3b816e2cdee78`
- Python: `3.13.5`
- `pyproject.toml` requires Python `>=3.13` and declares no runtime dependencies.
- No `uv.lock` is present.
- `langgraph`, `langgraph_checkpoint_sqlite`, and `qdrant_client` are not installed.
- The repository contains no configured LangGraph runtime, checkpoint store, Qdrant
  client, endpoint, collection schema, embedding interface, or external telemetry
  exporter.
- The existing Part 11 pipeline is plain deterministic Python. Session/project
  package persistence is implemented through the existing memory stores in
  `context_compression/persistence.py`; it is separate from any future execution
  checkpoint.
- The existing telemetry implementation is the metadata-only
  `CompressionTelemetry`/`LoggingTelemetrySink` boundary. It emits structured
  events to the configured Python logger; no dashboard or external metrics sink is
  configured.

## Specification basis

The Part 11 PDF states that the subsystem is a deterministic pipeline â€œwrapped by
LangGraph state,â€ lists Qdrant, repository summaries, file-level indexes, graph
queries, and cached packages as resolver sources, and sequences retrieval adapters
for Qdrant, repository summaries, and graph queries. Its state-management section
assigns working state to active LangGraph state, while session/project state is
persisted through the memory layer and survives restart. The architecture table
describes telemetry as visible in logs and dashboards.

The Part 12 PDF separately states that coordination state belongs to the
orchestration runtime and later sequences integration with the LangGraph
orchestration loop. No Part 12 implementation is included here.

## ADR-01: LangGraph and checkpoint integration

### Current evidence

The repository has no LangGraph dependency, lockfile resolution, graph execution
boundary, checkpoint package, or checkpoint configuration. The installed package
set contains only the editable project. `uv pip` in the current tool version does
not provide an index-resolution subcommand; PyPI metadata lookup reports
`langgraph` versions through `1.2.14` and `langgraph-checkpoint-sqlite` through
`3.1.1`, but this does not establish compatibility, API behavior, or a resolved
dependency graph for this project.

### Decision

**IMPLEMENTED for the approved local checkpoint boundary; production release
approval remains separate.** The direct dependencies, typed graph wrapper, and
SQLite lifecycle are now implemented and tested in the repository.

### Disposable compatibility proof

In a disposable Python `3.13.5` virtual environment, the following exact package
set resolved and installed successfully:

```text
langgraph==1.2.14
langgraph-checkpoint-sqlite==3.1.1
langgraph-checkpoint==4.2.0
langchain-core==1.6.10
langgraph-prebuilt==1.1.0
langgraph-sdk==0.4.6
aiosqlite==0.22.1
sqlite-vec==0.1.9
pydantic==2.14.1
```

The proof used `StateGraph` and `SqliteSaver` from the resolved packages. It
verified SQLite persistence after closing and reopening the saver, reopening from
a separate Python process, isolation of two `thread_id` values, interruption
before a node followed by resume from the committed checkpoint, and explicit
rejection of a database overwritten with invalid bytes (`sqlite3.DatabaseError`).
The proof state contained only small typed values; it did not validate the final
context-compression state schema or production privacy boundary.

The production wrapper stores only normalized request/configuration metadata,
source references, provenance, budget/package identity, and terminal status. It
does not checkpoint the arbitrary raw request or unrestricted evidence excerpts.
The existing deterministic Python pipeline remains independently callable.

The PDF does not select SQLite or any other checkpoint backend. SQLite remains a
possible initial backend only if the project approves it and the selected package
versions are resolved and tested. A future implementation must keep the existing
compression pipeline as plain Python and use thin LangGraph nodes, with working
state containing at least the request, source plan, evidence, ranking,
summarization, budget report, package, and terminal error. Session/project memory
must remain separate from execution checkpoints.

### Required approval and evidence

1. Approve compatible package versions and license/dependency policy for Python
   3.13.5.
2. Resolve the complete dependency graph and produce a lockfile.
3. Verify the selected checkpoint API, initialization, persistence, cleanup,
   resume, interruption, and restart behavior.
4. Approve checkpoint identity and lifecycle semantics, including prevention of
   repeated completed side effects.
5. Approve the state serialization/privacy boundary so unrestricted source payloads
   and secrets are not checkpointed.

### Frozen production contract

The implemented boundary uses the resolved packages and a versioned typed
working-state envelope containing the canonical request, source plan, evidence
references (not unrestricted excerpts), ranking/dedup summary, summary result,
budget report, package reference, and terminal error. A thin LangGraph node would
call the existing deterministic Python pipeline. `thread_id` plus an explicit
session/project scope would define checkpoint identity; completed side effects
would be marked before resume so replay cannot repeat them. Session/project memory
would remain owned by the existing memory stores, and Part 12 coordination events
would remain outside the checkpoint.

Migration defines schema version handling, cleanup/retention, interrupted
state recovery, incompatible checkpoint rejection, and redaction of sensitive
payloads. Unsupported schema versions fail explicitly; session/project memory
remains separate from checkpoints. Long-term retention and deployment permissions
remain operational decisions.

Recommended option: evaluate the current LangGraph release together with its
matching SQLite checkpoint package in an isolated branch/environment, then add
the dependencies only after resolution and restart tests pass. This is a
recommendation, not an approved dependency decision.

## ADR-04: Qdrant retrieval integration

### Current evidence

The Part 11 implementation sequence explicitly names a Qdrant retrieval adapter.
The repository has no Qdrant client, endpoint, credentials/configuration owner,
embedding model/version, vector dimensions, distance metric, collection schema,
filter contract, or payload-to-provenance mapping. No live integration environment
is configured.

### Decision

**BLOCKED pending project-owner decisions and infrastructure.** No fake adapter,
mock-only success path, arbitrary embedding model, or unconfigured production
default is added.

### Required decisions and acceptance evidence

1. Embedding model identity/version, dimensions, normalization, and ownership of
   query/document embedding generation.
2. Collection/vector schema, distance metric, payload fields, source IDs,
   locations, fingerprints, timestamps, confidence metadata, and filter semantics.
3. Endpoint, authentication, configuration ownership, integration environment,
   timeout, unavailable-service, and malformed-record behavior.
4. Deterministic adapter mapping into the existing `EvidenceChunk` contract and
   end-to-end tests through ranking, summarization, budget, packaging, and cache.

Viable options are (a) approve and operate a project-owned Qdrant deployment,
which supplies real semantic retrieval but adds service and embedding operations,
or (b) approve a local/offline Qdrant-compatible test environment first, which
reduces deployment risk but does not by itself establish production readiness.
Recommended option: approve the contract and local integration environment before
choosing a client or embedding model. This is a recommendation, not a deferral of
the PDF requirement.

### Contract investigation and options

The Part 11 PDF requires a resolver source named “Qdrant memory” and sequences
“retrieval adapters for Qdrant, repository summaries, and graph queries.” It
requires scored evidence with location anchors and provenance, but does not select
the embedding producer, vector dimensions, normalization, distance metric,
collection name/schema, endpoint, credentials owner, or retry policy.

The repository search found no Qdrant dependency, embedding interface, vector
contract, configured endpoint, collection declaration, or Qdrant integration test
environment. `ContextRetriever` currently reports a source type without an
adapter as `unsupported`; this is explicit behavior, not a completed Qdrant
implementation.

Candidate deployment options:

1. **Qdrant local mode for development/tests.** Low operational cost and suitable
   for deterministic contract tests, but it does not prove a managed deployment,
   authentication, availability, or production payload compatibility.
2. **Managed or separately operated Qdrant service.** Provides deployment-grade
   availability and operational controls, but requires endpoint/auth ownership,
   network policy, collection provisioning, timeout/retry behavior, and a live
   integration environment.
3. **Repository retrieval as complementary fallback.** Uses the existing
   repository adapter without new infrastructure, but cannot satisfy the PDF's
   explicitly named Qdrant adapter and is not a semantic-vector substitute.

Candidate embedding options cannot be approved from this repository because no
corpus language mix, model owner, resource budget, or embedding API is specified.
An external model with a fixed version and dimensions would provide semantic
retrieval but adds model distribution and resource cost; a locally hosted model
reduces service coupling but adds CPU/GPU and version-management cost. Selecting
either without an authoritative model contract would make package identity and
cache invalidation underspecified.

### Proposed, not approved, Qdrant contract

The eventual adapter should accept an injected embedding provider identified by
immutable `model_id`, `model_version`, `dimensions`, and `normalization`. The
collection should store one vector per source record and payload fields for
`source_id`, `location`, `content_fingerprint`, `repository_or_memory_scope`,
`revision_or_snapshot_id`, `observed_at`, `confidence`, `confidence_method_id`,
and a bounded evidence reference. Query filters should be explicit over source,
scope, revision, and freshness. The adapter should return validated
`EvidenceChunk` values, preserve authoritative retrieval metadata, and reject
malformed payloads or unsupported confidence rather than fabricating them.

Proposed failure semantics are bounded, deterministic retries only when the
approved client contract permits them; explicit `unavailable` for service
failure; explicit `failed` for timeout, malformed payload, dimension mismatch, or
metadata validation failure; and an empty successful result only for a successful
query with no matching records. These semantics remain proposals until the
client/service contract is approved.

### Minimum owner decisions

Before implementation, the project owner must approve:

1. Embedding model identity/version, dimensions, normalization, query/document
   embedding ownership, and licensing.
2. Collection name/schema, distance metric, payload mapping, filter semantics,
   source-fingerprint and revision ownership, and confidence/timestamp producers.
3. Local versus managed deployment, endpoint/auth configuration owner, network
   policy, integration-test environment, and retention/deletion policy.
4. Timeout, retry count/backoff, malformed-record handling, unavailable-service
   behavior, and deterministic cache/policy versioning.

Qdrant remains **BLOCKED BY PROJECT-OWNER DECISION AND MISSING INFRASTRUCTURE**.
No Qdrant dependency, embedding model, mock-only success path, or fake collection
schema is added by this pass.

### Authorized implementation status

The frozen model contract is now verified against the Hugging Face model API:
`Qwen/Qwen3-Embedding-0.6B` at revision
`97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, with the repository reporting
`sentence-transformers` as its library and the model configuration available at
that immutable revision. The implementation adds lazy
`SentenceTransformerEmbedder`, `QdrantConfig`, `QdrantStore`, and
`QdrantRetrievalAdapter` in `context_compression/qdrant.py`, plus deterministic
local-mode tests. Direct dependencies are `qdrant-client==1.15.1` and
`sentence-transformers==5.1.2`; `uv.lock` records the resolved transitive set.

The adapter uses a 1024-dimensional cosine collection, L2-normalized vectors,
versioned payloads, deterministic SHA-256 point IDs, explicit source-fingerprint
filtering, lazy model loading, persistent local mode, configurable server mode,
and bounded retry configuration. Model weights are not loaded during ordinary
test collection.

The real Qdrant local-mode backend is verified by the focused test module. The
opt-in model-backed embedding test remains **BLOCKED**, not passed: the pinned
model weights were not present in the Hugging Face cache and the bounded load
attempt made no cache progress. The local cache contained only approximately
18 KB of metadata/lock files and no model-weight snapshot. This is an
environment/model-artifact blocker, not a substitute model result.

Validation update: `uv lock --check` passed for the 96-package lockfile. The
focused Qdrant module ran 3 tests with 1 opt-in model test skipped; the 2
backend tests passed in 0.266 seconds and covered collection creation,
upsert/query, filtering, idempotent re-indexing, changed fingerprints,
deletion, and reopen behavior. The full suite ran 406 tests with 3 skips and
0 failures in 15.820 seconds. `python -m compileall -q src tests` and
`git diff --check` both passed. The opt-in model command was then attempted
with `RUN_QDRANT_MODEL_TESTS=1` and stopped after the bounded validation
window because no weights were acquired; it did not produce a model test
result.

The first local-mode run found that raw SHA-256 IDs were rejected by Qdrant's
local backend; IDs are now rendered as deterministic UUIDs derived from the
canonical SHA-256 digest. No cache, virtual environment, model cache, or user
data was deleted. Part 11 remains NO-GO until the pinned-model output test is
executed successfully.

Validation update: `uv lock --check` resolved successfully for the 96-package
lockfile. Running the focused Qdrant module with `uv run --no-sync` executed two
real persistent local-mode tests successfully, covering collection creation,
upsert/query, filtering, idempotent re-indexing, changed fingerprints, deletion,
and reopen behavior. The model-backed test is opt-in and was skipped because
`RUN_QDRANT_MODEL_TESTS=1` was not set and model weights were not available.
The first local-mode run found that raw SHA-256 IDs were rejected by Qdrant's
local backend; IDs are now rendered as deterministic UUIDs derived from the
canonical SHA-256 digest.

The normal `uv run` environment synchronization remained active while installing
large native packages, so the full unittest run did not complete in this window.
No cache, virtual environment, model cache, or user data was deleted.

## ADR-06: telemetry and structured logging

### Current state

**APPROVED AND IMPLEMENTED for the repositoryâ€™s current scope.**
`CompressionTelemetry` provides deterministic structured metadata-only events and
`LoggingTelemetrySink` delivers them through the configured Python logger. The
pipeline emits source resolution/retrieval, ranking, summary, budget, package,
cache, fallback, and terminal-failure outcomes. Tests cover deterministic fields,
metadata-only behavior, sink failure isolation, and pipeline emission.

The implementation does not emit raw excerpts, unrestricted source payloads, or
secrets. Telemetry is not part of package identity or pipeline decisions.

### External visibility decision

**DEFERRED / BLOCKED as an operational integration.** No external metrics or
dashboard destination is configured or approved. The PDFâ€™s â€œvisible in logs and
dashboardsâ€ wording establishes an observability goal, but does not identify a
provider, endpoint, ownership, retention policy, or deployment configuration.

Required owner decision: select an approved destination and define delivery,
authentication, retention, failure, and redaction policy. Until then, claims are
limited to verified structured logging visibility, not dashboard visibility.

## Decision table

| Boundary | Status | Current implementation | Remaining action |
| --- | --- | --- | --- |
| Deterministic compression pipeline | APPROVED / IMPLEMENTED | Plain Python pipeline with immutable contracts | None for this decision pass |
| Session/project package persistence | APPROVED / IMPLEMENTED | Existing memory stores and restart-safe serialization | Continue memory-backend validation |
| ADR-01 LangGraph state/checkpointing | IMPLEMENTED / VERIFIED LOCALLY | `LangGraphContextRunner` with SQLite checkpointing and versioned allowlisted state | Approve production rollout, retention, and operational deployment policy |
| ADR-04 Qdrant adapter | BLOCKED | No client or source/infrastructure contract | Approve embedding, vector, payload, deployment, and failure contracts |
| ADR-06 metadata-only telemetry | APPROVED / IMPLEMENTED | In-process recorder plus configured logger | None for approved scope |
| External telemetry/dashboard | DEFERRED / BLOCKED | No configured destination | Approve destination and operational ownership if release requires it |
| Part 12 coordination runtime | NOT STARTED | Not implemented | Outside this pass |

## Release implication

The context-compression contracts, deterministic pipeline, memory persistence,
structured logging, and verified LangGraph/SQLite working-state boundary are
implemented in the current tree.
Part 11 is not declared fully released because Qdrant is an explicitly sequenced
mandatory integration whose required source and infrastructure contracts remain
absent. No Part 12 work is started.
