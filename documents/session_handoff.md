## Documentation Location

All project documentation is stored in:

documents/

Future coding agents should read:

1. documents/session_handoff.md
2. documents/architecture.md
3. documents/roadmap.md
4. documents/progress.md
5. documents/coding_standards.md

---

# Session Handoff

## Project

Qwen3-Coder-Next

## Purpose

Qwen3-Coder-Next is a long-term autonomous software engineering agent project inspired by systems such as Codex, Claude Code, Gemini CLI, OpenHands, and Devin.

The goal is to build a modular agent runtime capable of:

* Understanding repositories
* Planning work
* Executing tasks
* Managing state
* Managing artifacts
* Interacting with models through adapters
* Using tools
* Recovering from failures
* Running autonomous software engineering workflows

Current development is Part 12 coordination: Phase 1 contracts and event replay are
implemented; task registry, leases, and dependency tracking are next. Complete
end-to-end agent workflows remain unfinished.

---

## Development Philosophy

Rules that must be followed:

1. Build foundation before intelligence.
2. No shortcuts.
3. No temporary hacks.
4. No unfinished placeholders pretending to be complete systems.
5. Every step must include smoke tests.
6. Existing tests must continue passing.
7. Architecture must remain modular.
8. Prefer composition over tight coupling.
9. Each step should introduce only the minimum functionality required.
10. Maintain clean public APIs.

---

## Current Phase

Part 12: Multi-Agent Coordination

Status: Phase 1 implemented. Next: task registry, leases, and dependency tracking.

Historical full-suite validation: 411 tests run, 408 passed, 3 skipped, zero failures.
No test suite was rerun for this documentation update.

Part 11 includes the deterministic compression pipeline, frozen
`evidence-support-v1` confidence policy, identity/cache behavior, concrete repository,
graph and memory rehydration, session/project package persistence, LangGraph/SQLite
checkpoint integration, metadata-only structured logging, and the Qdrant local backend.
Memory persistence remains separate from LangGraph execution checkpoints.

Part 11 remains NO-GO for full release acceptance: actual inference with
`Qwen/Qwen3-Embedding-0.6B` revision
`97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3` has not been verified because
model weights were unavailable. Local Qdrant backend tests do not replace that test.

Repository and graph adapters require explicit validated retrieval timestamps from
the retrieval caller; snapshot creation/publication time is not retrieval time.
Confidence scores describe deterministic engineering evidence support, not calibrated
probabilities, ranking scores, or graph-edge weights.

Approved ADR-05 p95 targets: 2 seconds for 10,000 retrieved chunks, 50 milliseconds
for warm-cache requests, and 5 seconds for a 5,000-file fixture. Historical output
records a 0.1530-second ranking measurement and a 0.0001129-second warm-cache
measurement (30 runs each). Ranking alone does not establish the compression target.
The repository benchmark is opt-in; no numeric result for it is recorded in the
integration decision record. Embedding and remote Qdrant latency remain separate.

Read `documents/coordination.md` for Phase 1 semantics and
`documents/decisions/part11_integration_decisions.md` for integration history.
Use its later authorized-implementation evidence; earlier investigation sections
still describe historical infrastructure absence. The coordination log is currently
in-process, and replay coverage includes history containing the snapshot anchor.
Durable event storage and a standalone snapshot-tail lifecycle are not established
by that coverage. Coordination checkpoints must not replace the future event log.

Part 6 provides typed test/review reports, deterministic command execution and normalization,
review findings, gate decisions, feedback bundles, and immutable quality artifacts.

Part 7 currently provides deterministic evaluation schemas, evidence normalization, rubric and
score computation, decision policy, structured feedback, audit persistence, golden scenarios,
and benchmark metrics without repository mutation or model execution.

Part 8 currently provides the versioned failure taxonomy/contracts, normalized failure ingress,
and read-only evidence capture. Deterministic rule-based classification and bounded strategy
selection, bounded recovery execution, the injected checkpoint/rollback boundary, terminal
ledger/metrics recording, and scenario/chaos/replay coverage are complete. Parts 9-11
subsystems and Part 12 Phase 1 are also implemented within their documented boundaries.

---

## Part 4 Step 1

Implemented:

* ResearchRequest
* SourceHandle
* EvidenceItem
* ResearchPacket
* SourcePolicy
* ResearchState

Verification:

* Schema creation
* Serialization and round-tripping
* State creation
* State update behavior
* Stable identifiers and versioned state behavior

---

## Part 4 Step 2

Implemented:

* ResearchRequestNormalizer
* ResearchNormalizationResult
* ResearchNormalizationError
* MalformedResearchRequestError
* MalformedSourcePolicyError

Verification:

* Successful normalization
* Deterministic output
* Request ID derivation
* Source policy normalization
* Malformed request handling
* Serialization compatibility

---

## Part 4 Step 4

Implemented:

* LocalRepositoryScanner
* RepositoryScanResult
* RepositoryScanError
* MalformedRepositoryScanRequestError
* scan_local_repository

Verification:

* Repository walking
* Path filtering
* Snippet extraction
* File sampling
* Read-only behavior
* Deterministic scan output
* Malformed input handling

---

## Part 4 Step 5

Implemented:

* ResearchEvidenceNormalizer
* ResearchEvidenceNormalizationResult
* ResearchEvidenceNormalizationError
* MalformedResearchEvidenceError

Verification:

* Evidence normalization
* Ranking order
* Deduplication behavior
* Freshness handling
* Provenance preservation
* Deterministic output
* Malformed input handling
* Read-only behavior

---

## Part 4 Step 6

Implemented:

* ResearchPacketAssembler
* ResearchPacketAssemblyError
* MalformedResearchPacketInputError

Verification:

* Packet assembly
* Deterministic packet output
* Evidence selection behavior
* Request context preservation
* Source policy preservation
* Provenance preservation
* Stable ordering
* Malformed input handling
* Read-only behavior

---

## Part 4 Step 7

Implemented:

* ResearchPipeline
* ResearchPipelineResult
* ResearchPipelineError
* MalformedResearchPipelineInputError

Verification:

* Complete research pipeline execution
* Deterministic pipeline output
* Correct stage ordering
* Proper reuse of existing components
* Request propagation
* Source policy propagation
* Evidence propagation
* Packet propagation
* Malformed input handling
* Read-only behavior

All verified.

---

## Part 4 Step 8

Implemented:

* ResearchPipelineObservability
* ResearchStageTrace
* ResearchFlowMetrics
* ResearchFailureRecord
* Structured stage logging
* Clarification-path signaling

Verification:

* Structured logging and trace records
* Stage transition visibility
* Clarification-path signaling
* Failure-state recording
* Deterministic observability output
* Malformed input handling
* Read-only behavior

All verified.

---

## Part 4 Step 9

Implemented:

* Planner-to-research handoff tests
* Complete research pipeline regression tests
* Clarification-path tests
* Read-only behavior tests
* Provenance and citation verification

Verification:

* Planner -> research -> coding handoff
* Complete research pipeline execution
* Deterministic replay on the same inputs
* Provenance preservation end to end
* Packet size and structure validity
* Clarification / underspecified request handling
* Unsafe-source rejection where applicable
* No filesystem mutation during research
* Stable observability / trace output
* Regression coverage for representative research tasks

All verified.

---

## Part 5 Step 1

Implemented:

* MemoryTier
* MemoryItem
* MemoryQuery
* MemoryResult
* SessionSummary
* ProjectDecision
* GlobalPattern
* MemoryEvent
* RetentionPolicy
* MemoryRevision
* MemoryState
* MemorySerializer

Verification:

* Schema validation
* Deterministic serialization
* Round-trip serialization
* Immutable state behavior
* Append-first state evolution
* Malformed payload handling
* Identifier stability
* Version preservation
* Backward-compatible deserialization

All verified.

---

## Part 5 Step 2

Implemented:

* RuntimeContext working_memory snapshot
* RuntimeContext active_task_id
* RuntimeContext working-memory helpers
* Orchestrator task activation for working-memory reset
* Executor integration with transient runtime working memory

Verification:

* Working memory exists in runtime state
* Working memory is task-scoped and transient
* Working memory can be reused within a single active task
* Working memory resets cleanly when task context is replaced
* State behavior is deterministic and immutable where expected
* Malformed payload handling
* Backward-compatible serialization unchanged because runtime state serialization was not modified

All verified.

---
## Part 5 Step 5

Implemented:

* MemoryRetriever
* retrieve_memory helper
* Tiered retrieval across working, session, and project memory
* Deterministic ranking and deduplication
* Canonical result serialization

Verification:

* Deterministic retrieval ordering
* Ranking order
* Deduplication behavior
* Provenance preservation
* Read-only behavior
* Malformed input handling

All verified.

---

## Part 3 Step 2

Implemented:

* PlannerRequestNormalizer
* PlannerNormalizationResult
* PlanningNormalizationError
* MalformedPlannerRequestError

Verification:

* Successful normalization
* Deterministic output
* Metadata normalization
* Constraint normalization
* Malformed request handling
* Serialization compatibility

---

## Part 3 Step 3

Implemented:

* DecompositionEngine
* PlanningDecompositionError
* MalformedDecompositionRequestError
* PlanDraft
* PlanSubgoal

Verification:

* Successful decomposition
* Deterministic output
* Structured draft generation
* Plan step generation
* Subgoal generation
* Planner state integration
* Malformed request handling

---

## Part 3 Step 4

Implemented:

* DependencyResolver
* PlanningDependencyError
* MalformedPlanDraftError
* PlanGraph generation
* Stable topological ordering

Verification:

* Dependency graph creation
* Deterministic graph generation
* Edge generation
* Topological ordering
* Planner state integration
* Malformed draft handling
* Serialization compatibility

---

## Part 3 Step 5

Implemented:

* PlanValidator
* PlanningValidationError
* MalformedPlanGraphError
* ValidationReport generation
* Structural integrity checks

Verification:

* Valid graph
* Empty graph
* Duplicate identifiers
* Invalid dependency references
* Unreachable nodes
* Malformed graphs
* Deterministic validation
* ValidationReport serialization

---

## Part 3 Step 6

Implemented:

* PlanningArtifactSerializer
* PlanningSerializationError
* MalformedPlanningSerializedDataError
* Canonical JSON serialization helpers

Verification:

* Serialization
* Deserialization
* Deterministic output
* Round-trip equality
* Schema version compatibility
* Malformed serialized input
* Backward compatibility

---

## Part 3 Step 7

Implemented:

* PlanningPipelineResult
* PlanningRuntimeResult
* RuntimeContext planning entry point
* Orchestrator planning hook
* Existing execution lifecycle preserved

Verification:

* Runtime invokes planner
* Planning pipeline integration
* Runtime receives planning output
* Deterministic integration behavior
* Existing runtime behavior remains unchanged
* Backward compatibility

---

## Completed Steps

### Step 1

Define policy and schema boundaries.

Implemented:

* RequestEnvelope
* ResponseEnvelope
* WorkspaceContext
* ExecutionPolicy
* FileResult
* CommandResult
* ArtifactDescriptor
* AuditEvent

### Step 2

Workspace resolution boundaries created.

Implemented:

* WorkspaceResolutionRequest
* WorkspaceResolutionResult
* WorkspaceResolver
* StaticWorkspaceResolver

### Step 3

Safe file reads created.

Implemented:

* FileReadErrorCode
* FileReadRequest
* FileReadResult
* FileReadService
* DeterministicFileReadService

### Step 4

Filesystem operations boundary and safe mutation support created.

Implemented:

* FileSystemOperationType
* FileSystemOperation
* FileSystemOperationOutcome
* FileSystemOperator
* DeterministicFileSystemOperator
* FileMutationType
* FileMutationRequest
* FileMutationPreflightResult
* FileMutationResult
* FileMutationService
* DeterministicFileMutationService

### Step 5

Diff generation boundary created.

Implemented:

* DiffRequest
* DiffResult
* DiffService
* DeterministicDiffService

### Step 6

Command runner boundary created.

Implemented:

* CommandRunErrorCode
* CommandRequest
* CommandRunResult
* CommandRunner
* DeterministicCommandRunner

### Step 7

Artifact registry and audit logging created.

Implemented:

* Artifact registry contracts
* Audit logger contracts
* Deterministic artifact registry
* Deterministic audit logger
* Persistence and reload behavior
* Provenance tracking
* Request traceability

### Step 8

Tool adapter and integration tests created.

Implemented:

* Tool adapter abstraction
* Deterministic adapter implementation
* Request normalization
* Response normalization
* Service routing
* End-to-end integration tests

### Step 2

Core contract definitions created.

Implemented:

* Task contracts
* State contracts
* Model contracts
* Artifact contracts

### Step 3

Configuration system created.

Implemented:

* AppSettings
* Environment loading
* Typed configuration
* Configuration smoke tests

### Step 4

Logging infrastructure created.

Implemented:

* Formatter system
* Logger setup
* ApplicationLogger
* File logging
* Console logging
* Logging smoke tests

### Step 5

State management system created.

Implemented:

* StateStore
* StateManager
* State exceptions
* Lifecycle operations
* State smoke tests

### Step 6

Model gateway abstraction created.

Implemented:

* BaseModelAdapter
* StubModelAdapter
* ModelGateway
* Gateway exceptions
* Gateway smoke tests

The task-model gateway still has a stub path; Part 11 separately implements a lazy
pinned Sentence Transformers embedding provider whose actual model output is unverified.

### Step 7

Orchestration shell created.

Implemented:

* RuntimeContext
* Orchestrator
* Context factory
* Runtime smoke tests

Current orchestrator only logs activity and returns placeholder responses.

### Step 8

Artifact management system created.

Implemented:

* ArtifactStore
* ArtifactManager
* Artifact exceptions
* Artifact lifecycle operations
* Artifact smoke tests

Artifacts are currently in-memory only.

### Step 9

Runtime bootstrap system created.

Implemented:

* RuntimeBootstrap
* Startup lifecycle
* Shutdown lifecycle
* Bootstrap integration tests

Bootstrap now uses the logging system instead of print statements.

### Step 10

Execution skeleton created.

Implemented:

* Executor
* ExecutionResult
* Task lifecycle transitions
* Executor smoke tests

Current execution flow:

PENDING -> RUNNING -> SUCCEEDED

Executor currently:

* Creates task state
* Updates task state
* Calls stub model gateway
* Calls orchestration shell
* Returns execution result

Planning and controlled tooling are implemented as subsystems; this historical
execution skeleton does not establish a complete autonomous agent workflow.

---

## Current Architecture

Implemented modules:

```text
src/qwen3_coder_next/

bootstrap/
config/
contracts/
logging/
state/
adapters/
runtime/
artifacts/
execution/
planning/
prompts/
memory/
tools/
evaluation/
local_tooling/
```

Core flow:

```text
RuntimeBootstrap
        |
        v
RuntimeContext
        |
        v
Orchestrator
        |
        v
Executor
        |
        +--> StateManager
        |
        +--> ModelGateway
        |
        +--> ArtifactManager
```

---

## Current Test Status

Last recorded full-suite run (historical; not rerun for this documentation update):

```bash
uv run --no-sync python -m unittest discover -s tests -q
```

Result:

```text
411 tests run
408 passed
3 skipped
0 failures
```

Repository State:

```text
Part 12 Phase 1 implemented
Part 11 pinned-model verification blocked
```

---

## Current Model Status

Current adapter:

```text
StubModelAdapter
```

Behavior:

```text
Input  -> ModelGateway
Output -> Fixed ModelResponse
```

This describes the stub task-model adapter only. Part 11 provides Qdrant and a lazy
local embedding provider; pinned-model execution and production service deployment
are not verified. No external telemetry/dashboard destination is configured.

---

## What Does NOT Exist Yet

The following remain outside the implemented subsystem boundaries:

* Part 12 task registry, leases, and dependency scheduling (next phase).
* Routing, arbitration, and coordination LangGraph integration.
* Durable coordination event storage and complete multi-agent workflows.
* Complete autonomous task execution through production model providers.
* Verified pinned embedding-model inference and production Qdrant deployment.
* External telemetry exporter/dashboard delivery.

---

## Important Constraints

Do not:

* Rewrite existing architecture
* Remove smoke tests
* Break public APIs
* Introduce external services without roadmap approval
* Add business logic unrelated to the current roadmap step

Do:

* Read architecture.md
* Read roadmap.md
* Read progress.md
* Read coding_standards.md

before making architectural changes.

---

## Next Step

Current target:

```text
Part 12: task registry, leases, and dependency tracking
```

---

## Repository Root

```text
Qwen3-Coder-Next/
├── README.md
├── docs/
│   ├── vision.md
│   ├── architecture.md
│   ├── roadmap.md
│   ├── progress.md
│   ├── coding_standards.md
│   └── session_handoff.md
├── src/
├── tests/
├── configs/
├── scripts/
└── docs/
```

---

## Historical Foundation Milestone (superseded by Current Phase above)

Date: 2026-07-20

Completed Foundation Steps:

```text
1
2
3
4
5
6
7
8
9
10
```

Test Status:

```text
205 passing at this historical milestone only
0 failing
```

Repository State:

```text
Healthy
Part 4 Step 9 complete
```
