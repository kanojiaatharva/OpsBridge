# Architecture — OpsBridge

## Architecture choice

Use a **modular monolith** for the MVP: one FastAPI application, one PostgreSQL database and a separate React frontend. Keep module boundaries clean without introducing distributed systems overhead.

## High-level architecture

```mermaid
flowchart TD
  U[Operations user] --> FE[React + TypeScript dashboard]
  FE --> API[FastAPI application]
  API --> AUTH[Authentication / role checks]
  API --> DET[Deterministic exception engine]
  API --> ORCH[Agent orchestration]
  DET --> DB[(PostgreSQL)]
  ORCH --> TOOLS[Read-only tool registry]
  TOOLS --> CONN[Connector adapters]
  CONN --> DB
  CONN --> DOC[Document / email records]
  ORCH --> LLM[LLM provider adapter]
  ORCH --> EVID[Evidence collector]
  EVID --> DB
  API --> ACT[Action proposal service]
  ACT --> APPROVE[Server-side approval gate]
  APPROVE --> SANDBOX[Sandbox action executor]
  SANDBOX --> DB
  API --> AUDIT[Audit log service]
  AUDIT --> DB
```

## Suggested backend modules

```text
backend/app/
├── main.py
├── api/              # route handlers; HTTP concerns only
├── core/             # config, logging, exceptions
├── db/               # session, models, migrations
├── schemas/           # request/response validation
├── connectors/        # ERP, supplier email, invoice/document adapters
├── services/          # detection, evidence, action, audit services
├── agent/             # orchestration, prompts, tool registry, provider adapter
└── tests/             # unit, integration and contract tests
```

## Data flow

1. **Ingest:** CSV/JSON or a connector adapter produces validated canonical records.
2. **Persist:** records are stored in PostgreSQL with stable external/source IDs.
3. **Detect:** deterministic rules create or refresh exception records.
4. **Investigate:** agent orchestration selects explicit read tools and fetches relevant records.
5. **Correlate:** backend resolves relationships using SKU, PO ID, supplier ID, invoice ID and order ID.
6. **Explain:** LLM may summarise the retrieved facts into a validated response schema. All calculations remain backend-owned.
7. **Propose:** action service creates a pending action record.
8. **Approve:** authenticated user approves or rejects via a dedicated endpoint.
9. **Execute:** sandbox executor performs a permitted simulated write, then records outcome.
10. **Audit:** every state change is appended to the audit log.

## Architecture principles

- **Deterministic core, probabilistic interface:** business calculations and policy checks belong in code; LLM handles intent, synthesis and drafting.
- **Evidence before explanation:** retrieve source records first; never ask the model to invent missing business context.
- **Least privilege:** separate read tools from write/action tools.
- **Explicit state transitions:** no hidden “agent did something” state.
- **Replaceable adapters:** real connectors can later implement the same interface as simulated connectors.
- **Graceful degradation:** app must still demonstrate deterministic findings when the LLM provider is unavailable.

## Deployment for the showcase

Local-first is acceptable: React dev server, FastAPI and Dockerised PostgreSQL. A hosted deployment is optional. If deployed, use managed secrets/environment variables, HTTPS and a database with access restricted to the backend.

## Avoid for MVP

- Microservices and Kubernetes.
- Kafka/event streaming unless the implementation genuinely needs it.
- A separate vector database; start with SQL and PostgreSQL full-text search. Add pgvector only if document retrieval quality needs it.
- Multi-agent orchestration for tasks a single controlled workflow can perform.
