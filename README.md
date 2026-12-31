<div align="center">

<br/>

# Qwen3CoderNext

### A local-first coding agent framework — Codex-style repository automation, without handing your codebase to a black box.

<br/>

**Your repo. Your machine. Your rules.**

<br/>

[![Status](https://img.shields.io/badge/status-early%20development-yellow?style=for-the-badge)](https://github.com/neural-agi/Qwen3-coder-next)
[![Tests](https://img.shields.io/badge/recorded%20tests-408%20passed%20%2F%203%20skipped-brightgreen?style=for-the-badge)](https://github.com/neural-agi/Qwen3-coder-next/tree/main/tests)
[![Python](https://img.shields.io/badge/python-3.13%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![uv](https://img.shields.io/badge/package%20manager-uv-purple?style=for-the-badge)](https://github.com/astral-sh/uv)

<!-- TODO: Add CI badge once GitHub Actions is configured -->

<br/>

**[🤔 Why This Exists](#-why-this-exists) · [✨ What Makes It Different](#-what-makes-it-different) · [🏗 Architecture](#-architecture-overview) · [📦 Install](#-installation) · [🗺 Roadmap](#-roadmap) · [🤝 Contributing](#-contributing)**

</div>

---

## 🤔 Why This Exists

Every major AI coding agent forces the same trade-off: ship your repository to a vendor's cloud, or give up autonomous workflows entirely.

That trade-off is unnecessary. And it's expensive:

- Your code — env vars, internal tooling, proprietary logic — leaves your machine
- Execution is opaque. You can't audit what the agent actually did to your codebase
- You're locked to one provider's roadmap, pricing, and uptime
- Most agent codebases calcify into unmaintainable spaghetti before the approach is even proven

**Qwen3CoderNext exists because "autonomous" and "auditable" shouldn't be opposites.**

It's a coding agent foundation built on infrastructure you control, where every read, write, and command is logged, checksummed, and replayable — before any autonomous behavior is layered on top.

---

## 📍 Current Development Status

This project is under active development, built incrementally with a completed-layer-first discipline.

**Completed:**
- Foundation Layer
- Local Tooling Layer
- Planning Layer
- Failure Recovery Layer — Steps 1-9 complete
- Repository Intelligence — Part 9 Steps 1-9 complete
- Code Knowledge Graph — Part 10 Steps 1-8 complete

**Current focus:**
- Part 12 Multi-Agent Coordination: Phase 1 contracts and event replay implemented.
- Next: task registry, leases, and dependency tracking.
- Part 11 Context Compression includes persistence, concrete rehydration, the frozen
  `evidence-support-v1` confidence policy, deterministic identity, LangGraph/SQLite
  checkpointing, structured logging, and the Qdrant local backend.
- Part 11 release acceptance remains NO-GO: pinned embedding-model validation is
  incomplete because model weights were unavailable. End-to-end agent workflows
  remain unfinished.

---

## ✨ What Makes It Different

|  | Typical Cloud Coding Agents | Qwen3CoderNext |
|---|---|---|
| **Where it runs** | Vendor's cloud | Your machine / your infra |
| **Execution visibility** | Opaque | Append-only, sequence-numbered audit log |
| **Repo boundaries** | Implicit, trust-based | Explicitly enforced |
| **Generated files** | Ephemeral | Checksum-verified, versioned, provenance-tracked |
| **Provider lock-in** | High | Model-gateway abstraction — swap providers freely |
| **Build philosophy** | Ship autonomy, bolt on reliability later | Deterministic infrastructure first, intelligence layered on top |

---

## 🔑 Key Features

- **Local-first execution** — your repository and credentials never have to leave your machine
- **Enforced workspace boundaries** — the agent physically can't wander outside the repo it's working in
- **Safe, reversible file operations** — reads, patches, and writes go through a controlled pipeline, not raw filesystem access
- **Full audit trail** — every action is append-only logged and replayable, so you always know what happened and why
- **Provenance-tracked artifacts** — every generated file is checksum-verified with a supersede history, never silently overwritten
- **Provider-independent model gateway** — change models without rearchitecting your workflow
- **Built to be understood** — modular, contract-driven components instead of one sprawling agent loop

---

## 🏗 Architecture Overview

```mermaid
flowchart TD
    U[User / CLI] --> O[Orchestrator]

    O --> PL[Planning Layer]
    O --> MG[Model Gateway]
    O --> TF[Tool Framework]

    PL --> RI[Repository Intelligence]
    RI --> KG[Code Knowledge Graph]

    TF --> FS[Filesystem Service]
    TF --> CMD[Command Execution]
    TF --> AR[Artifact Registry]

    FS --> AL[Audit Log]
    CMD --> AL
    AR --> AL

    O --> FR[Failure Recovery]
    FR --> CP[Checkpoint / Rollback]
    FR --> LED[Recovery Ledger / Metrics]

    RI -.->|repository facts| PL
    KG -.->|code structure / traversal| PL

    O -.->|integration in progress| EX[Execution]
    O -.->|not yet fully wired| MEM[Memory]
```

> **Solid lines** = implemented, validated, and available as project components.
> **Dashed lines** = implemented boundaries that are not yet fully wired into the runtime agent loop.

**Component breakdown:**

| Component | Role | Status |
|---|---|---|
| **Orchestrator** | Coordinates planning, tools, recovery, and runtime execution boundaries | ✅ |
| **Planning Layer** | Request normalization, task decomposition, dependency resolution, artifact generation | ✅ |
| **Model Gateway** | Routes requests across supported model providers | ✅ |
| **Tool Framework** | Contract, registry, manager, and tool adapter infrastructure | ✅ |
| **Filesystem Service** | Workspace boundaries, safe reads/writes, patches, and diffs | ✅ |
| **Artifact Registry** | Checksum, provenance, and supersede tracking for generated files | ✅ |
| **Audit Log** | Append-only, sequence-numbered action history | ✅ |
| **Failure Recovery** | Failure classification, strategy selection, bounded execution, checkpoint/rollback, ledger/metrics, scenario tests | ✅ |
| **Repository Intelligence** | Scanning, classification, dependency hints, summaries, persistence, incremental refresh, queries, fixture integration | ✅ |
| **Code Knowledge Graph** | Graph contracts, parser adapters, relation normalization, storage, traversal, invalidation, export | ✅ |
| **Memory** | Working memory and session/project persistence, including context packages | Implemented subsystem; agent workflow integration pending |
| **Context Compression** | Retrieval, ranking, extraction, budgets, provenance, cache, persistence, LangGraph/SQLite, Qdrant local backend | Implemented; pinned-model validation blocked |
| **Coordination** | Versioned contracts, append-only in-process history, deterministic replay | Part 12 Phase 1 implemented |
| **Agent Core** | End-to-end task execution and runtime wiring across the completed layers | 🚧 Active |

---

## 📊 Current Status

### ✅ Foundation Layer — Complete

- Core contracts (artifact, model, runtime, state, task)
- Configuration system (settings, loader, defaults)
- Structured logging infrastructure
- State management (manager, store)
- Model gateway and adapter layer
- Runtime context and orchestrator shell
- Artifact manager and store
- Prompt infrastructure (contracts, loader, registry)
- Evaluation foundation

### ✅ Local Tooling Layer — Complete

- Workspace resolution and boundary enforcement
- Filesystem service abstraction
- Safe file reads, writes, and patch application
- Diff generation
- Command execution
- Artifact registry
- Audit logging
- Tool adapter integration

### ✅ Planning Layer — Complete

- Request normalization
- Task decomposition
- Dependency resolution
- Validation
- Planner state management
- Artifact generation
- Deterministic serialization
- Runtime integration

### ✅ Repository Intelligence — Complete

- Part 9 Steps 1-9 complete
- Immutable repository contracts and snapshot schema
- Deterministic repository scanning and ignore handling
- File classification and language detection
- Shallow dependency hint extraction
- File and folder summary generation
- Manifest persistence
- Incremental refresh and change journaling
- Snapshot-backed query service
- Fixture-driven end-to-end integration tests

### ✅ Code Knowledge Graph — Steps 1-8 Complete

- Immutable graph schemas and canonical IDs
- Parser adapter boundary with deterministic Python AST parsing
- Relation normalization and symbol resolution
- Persistent graph snapshot storage and publication
- Bounded deterministic graph traversal
- Invalidation and incremental reconciliation
- JSON, CSV, and text graph export

### 🚧 Agent Core — In Progress

- Wiring the completed layers into the orchestrator
- Building real end-to-end task execution
- Runtime integration of repository intelligence and graph services
- First complete CLI workflow

---

## 🎯 Target Experience

> *Agent Core is not yet complete. This is the full intended workflow once it lands.*

```
You: "Refactor the auth module to use the new session interface."
          │
          ▼
    Planning Layer
    (decomposition · dependency resolution · artifact generation)
          │
          ▼
    Research Layer
    (schemas · state · request normalization · source policy)
          │
          ▼
    Execution
    (controlled, audited, boundary-enforced)
          │
          ▼
    Local Tooling
    (filesystem reads · patch application · command execution)
          │
          ▼
    Audit Log
    (every action checksummed and replayable)
          │
          ▼
    Artifacts
    (provenance-tracked · versioned · never silently overwritten)
          │
          ▼
    Human Approval Gate
          │
          ▼
    Main Branch
```

---

## 📦 Installation

Requires Python 3.13+.

```bash
git clone https://github.com/neural-agi/Qwen3-coder-next.git
cd Qwen3-coder-next
uv sync
```

---

## 🧪 Quick Start

The fastest way to verify the foundation is solid while Agent Core is being built:

```bash
uv run python -m unittest discover -s tests -v
```

**Historical full-suite validation: 411 tests run, 408 passed, 3 skipped, zero failures.**
This is the last recorded result, not a fresh run for this documentation update.

Repository and graph retrieval adapters require explicit, validated retrieval
timestamps supplied by the retrieval caller. Snapshot creation/publication time
is not retrieval time. Confidence uses deterministic engineering evidence-support
scores, not calibrated probabilities or vector similarity scores.

Approved ADR-05 p95 targets are 2 seconds for compression of 10,000 already
retrieved chunks, 50 milliseconds for warm cache requests, and 5 seconds for a
5,000-file repository fixture. Historical output recorded a 10,000-chunk ranking
measurement of 0.1530 seconds and a warm-cache measurement of 0.0001129 seconds
(30 runs each). The ranking measurement alone does not verify the full compression
target. The 5,000-file test is opt-in; no numeric result is recorded in the
[integration decision record](documents/decisions/part11_integration_decisions.md).
Embedding and remote Qdrant latency are separate from these local measurements.

| Test Tier | Coverage |
|---|---|
| `tests/smoke/` | Deterministic subsystem and contract smoke tests — contracts, configuration, logging, state, tooling, planning, recovery, repository intelligence, graph foundations, runtime, and subsystem boundaries |
| `tests/unit/` | Deep subsystem-level tests — detailed coverage for local tooling and core infrastructure |
| `tests/integration/` | End-to-end integration coverage — local tooling and repository-intelligence integration flows |

---

## 📁 Repository Structure

```
Qwen-3-Coder-Next/
├── src/qwen3_coder_next/
│   ├── __main__.py              # CLI entry point
│   ├── adapters/                # model gateway, base adapter, exceptions
│   ├── artifacts/                # artifact manager and store
│   ├── bootstrap/                # app bootstrap, runtime initialization
│   ├── config/                   # settings, loader, defaults
│   ├── contracts/                # core type contracts — artifact, model, runtime, state, task
│   ├── evaluation/                # evaluation contracts, evaluator, simple_evaluator
│   ├── execution/                 # execution contracts and result types
│   ├── extractors/                # graph relation normalization and symbol resolution
│   ├── graph/                     # graph schemas, storage, traversal, invalidation, export
│   ├── local_tooling/             # filesystem, reads, mutations, diff, commands,
│   │                               # artifact registry, audit, resolution, adapter, contracts
│   ├── logging/                    # formatter, logger, setup
│   ├── memory/                     # schemas, state, contracts, manager, store
│   ├── parsers/                    # parser contracts and language adapters
│   ├── planning/                   # contracts, planner, decomposition, validation
│   ├── repo_intelligence/          # repository contracts, scanner, classifier, dependencies,
│   │                                # summaries, manifests, refresh, query services
│   ├── research/                   # research schemas, state, source policy, pipeline
│   ├── prompts/                    # contracts, loader, registry
│   ├── runtime/                    # orchestrator, runtime context
│   ├── state/                      # state manager and store
│   ├── tools/                      # contracts, registry, manager, echo_tool
│   └── utils/
│
├── tests/
│   ├── smoke/                   # Deterministic subsystem and contract smoke tests
│   ├── unit/                    # Deep subsystem-level tests
│   └── integration/             # End-to-end subsystem integration tests
│
├── documents/                   # internal architecture docs
│   ├── architecture.md
│   ├── vision.md
│   ├── roadmap.md
│   ├── coding_standards.md
│   ├── progress.md
│   └── session_handoff.md
│
├── Roadmap and Module wise expansion/   # 15 PDFs — full Tier 3 roadmap
│   ├── Part 1: Foundation
│   ├── Part 2: Filesystem + Local Tooling
│   ├── ... (Parts 3–14)
│   └── Part 15: Near-Codex Integrated System
│
├── logs/                        # application.log — the system already runs
├── pyproject.toml, uv.lock
└── README.md
```

---

## 📚 Documentation

**`documents/`** — Internal architecture specifications, coding standards, progress tracking, and session context. Start here before touching code.

**`Roadmap and Module wise expansion/`** — 15 PDFs covering the complete Tier 3 roadmap from Foundation through Near-Codex Integrated System. If you want to understand the layering decisions, start with the master roadmap PDF.

---

## 🗺 Roadmap

| Layer | Focus | Status |
|---|---|---|
| Foundation | Contracts, config, logging, state, model gateway, orchestrator, artifacts | ✅ Complete |
| Local Tooling | Filesystem, reads/writes, commands, audit, artifact registry | ✅ Complete |
| Planning Layer | Request normalization, task decomposition, dependency resolution, runtime integration | ✅ Complete |
| Failure Recovery | Failure classification, recovery strategy, execution, rollback, ledger/metrics, chaos validation | ✅ Complete |
| Repository Intelligence | Contracts, scanning, classification, dependency hints, summaries, persistence, refresh, queries, integration tests | ✅ Complete |
| Code Knowledge Graph | Graph contracts, parsing, normalization, storage, traversal, invalidation, export, Repository Intelligence integration | ✅ Steps 1-8 |
| **Agent Core** | **Runtime integration, real task execution, CLI** | **🚧 Active** |
| Execution Layer | Controlled execution pipeline and autonomous task execution | 🚧 In Progress |
| Memory Layer | Working memory, session/project stores, context-package persistence | Implemented subsystem; end-to-end integration pending |
| Autonomous Workflows | End-to-end task execution with human approval gates | 📋 Planned |
| Multi-Agent Architecture | Coordination contracts and event replay | Part 12 Phase 1 implemented; registry, leases, dependencies next |

The full 15-part roadmap is documented in `Roadmap and Module wise expansion/`.

---

## 👥 Who This Is For

**Privacy-conscious developers and teams** who can't or won't send proprietary code, internal tooling, or environment secrets to a third-party cloud agent.

**Teams under compliance constraints** — legal, financial, healthcare — where code leaving the machine isn't an option, but autonomous development workflows still are.

**OSS maintainers** who want reproducible, auditable automation in CI without a vendor dependency.

**Builders and researchers** who want a clean, contract-driven foundation to build agent behavior on top of — rather than forking an opinionated monolith and fighting its design assumptions.

---

## 🤝 Contributing

Qwen3CoderNext is early — contributing now means shaping the foundation, not just adding to it.

Read **[CONTRIBUTING.md](CONTRIBUTING.md)** for full setup instructions, coding guidelines, pull request expectations, and the project philosophy before opening anything.

**The short version:**
- Open an issue before large changes — architecture decisions need to stay consistent with existing contracts
- Tests are not optional — every subsystem has smoke, unit, and integration coverage; PRs that reduce coverage don't merge
- Read the relevant `documents/` spec and roadmap PDF for the module you're touching — it saves significant back-and-forth

**Where to contribute right now:**

| Area | What's Needed |
|---|---|
| 🚧 **Agent Core** | Orchestrator integration, end-to-end task execution, memory wiring, CLI entrypoint |
| 🚧 **Repository / Graph Integration** | Connect repository intelligence and graph services to runtime workflows |
| 🧪 **Test Coverage** | Additional integration, regression, and end-to-end tests across completed layers |
| 📚 **Documentation** | Architecture docs, setup guides, examples, and subsystem documentation |

---

## 💡 Design Philosophy

> Most agent projects ship a capable-looking agent first and try to add reliability later. The result is an autonomous system that's hard to trust, hard to debug, and hard to extend — because the foundation wasn't built for those properties.

Qwen3CoderNext uses **deterministic, testable infrastructure first.** Subsystem
contracts and validation status are tracked separately from release acceptance.
Independent coordination work can proceed while pinned-model artifact verification
remains blocked.

The long-term target is a fully autonomous, multi-agent development platform — repository understanding, persistent memory, multi-model collaboration, human approval gates — that never asks you to give up visibility into what it's doing or where your code lives.

**Historical validation: 411 tests run, 408 passed, 3 skipped, zero failures.
Part 11 subsystem implementation is present with pinned-model validation blocked;
Part 12 Phase 1 is implemented. Full agent workflows remain in development.**

---

## 📄 License

Qwen3CoderNext is licensed under the **MIT License**.

You're free to use, modify, distribute, and build upon this project in accordance with the terms of the license.

See the [LICENSE](LICENSE) file for the full license text.

---

<div align="center">

Built by [@neural-agi](https://github.com/neural-agi)

[![GitHub stars](https://img.shields.io/github/stars/neural-agi/Qwen3-coder-next?style=social)](https://github.com/neural-agi/Qwen3-coder-next)
[![GitHub forks](https://img.shields.io/github/forks/neural-agi/Qwen3-coder-next?style=social)](https://github.com/neural-agi/Qwen3-coder-next/fork)
[![GitHub watchers](https://img.shields.io/github/watchers/neural-agi/Qwen3-coder-next?style=social)](https://github.com/neural-agi/Qwen3-coder-next)

</div>
