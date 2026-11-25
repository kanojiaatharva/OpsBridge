# Architecture Decision Log

Record material decisions here. Add a date, context, decision and consequences for each new entry.

## ADR-001 — Modular monolith for MVP

- **Status:** Accepted
- **Decision:** One FastAPI backend, one PostgreSQL database and one React frontend.
- **Reason:** Solo development and short timeline; boundaries can be maintained in code without deployment complexity.
- **Consequence:** Scaling and deployment separation can be revisited after validating demand.

## ADR-002 — Deterministic business calculations

- **Status:** Accepted
- **Decision:** Stock shortage, date comparisons and invoice arithmetic are implemented in typed backend services, not delegated to an LLM.
- **Reason:** Results must be repeatable, testable and auditable.
- **Consequence:** The model receives calculated values and source references to explain, not recompute.

## ADR-003 — Simulated integrations for showcase

- **Status:** Accepted
- **Decision:** Use local seed data and mock ERP/email adapters in the MVP.
- **Reason:** Live enterprise credentials and API setup are outside a short solo build.
- **Consequence:** All UI and demo material must label these as simulated. Connector interfaces should remain replaceable.

## ADR-004 — Human approval before writes

- **Status:** Accepted
- **Decision:** The agent can prepare a pending action but cannot execute it. A backend-authorised operator must approve.
- **Reason:** The project demonstrates controlled enterprise automation rather than unrestricted autonomy.
- **Consequence:** Action proposal, approval, execution and audit are separate states and endpoints.

## ADR-005 — No vector database requirement for first slice

- **Status:** Accepted
- **Decision:** Start with relational queries and basic PostgreSQL text search; pgvector is optional.
- **Reason:** The initial evidence set is small and strongly structured around known IDs.
- **Consequence:** Add embeddings only after a retrieval evaluation demonstrates a measurable need.
