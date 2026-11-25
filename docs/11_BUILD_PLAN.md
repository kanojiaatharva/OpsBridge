# Build Plan — Event Slice and Ten-Day MVP

## Priority rule

Finish the end-to-end happy path before adding breadth. A complete workflow with transparent limits is better than many unfinished integrations.

## Event-ready three-day slice

Use this plan when the showcase is only a few days away.

### Day 1 — Data and deterministic core

- Set up repo, backend, database and dashboard shell.
- Load the supplied synthetic dataset.
- Implement three deterministic checks: stock shortage, supplier ETA delay and invoice/PO price mismatch.
- Expose a simple exceptions endpoint.
- Verify the expected 24-unit shortage and ₹6,000 price variance.

**Exit criteria:** sample data imports, three exceptions are visible via API, and calculations are tested.

### Day 2 — Evidence and investigation

- Implement read-only tools over the data model.
- Build an investigation service that creates an evidence packet.
- Add an LLM provider adapter or an explicitly labelled deterministic mock mode.
- Validate output schema and evidence references.
- Create the investigation detail screen.

**Exit criteria:** the primary question returns a structured answer with source records and limitations.

### Day 3 — Approved action and demo polish

- Implement action proposal, approve/reject and sandbox execution.
- Add an audit trail.
- Complete the four-minute demo path.
- Test connector failure, rejected action and repeated execution.
- Prepare a fallback recording and README screenshots.

**Exit criteria:** one safe end-to-end flow works from exception to approved sandbox action.

## Full ten-day plan

| Day | Focus | Deliverable |
|---|---|---|
| 1 | Project foundation | Repo, FastAPI, React shell, PostgreSQL, Docker |
| 2 | Data | Canonical schema, synthetic dataset, import/validation |
| 3 | Connectors | CSV/JSON and simulated ERP adapter; invoice/email parser |
| 4 | Detection | Three deterministic exception types and tests |
| 5 | Evidence | Evidence store, retrieval service, source viewer |
| 6 | Agent | Tool registry, orchestration, structured outputs, fallback mode |
| 7 | Actions | Proposal, server-side approval, sandbox executor, audit |
| 8 | UI | Overview, exception inbox, investigation, action/audit screens |
| 9 | Evaluation | 20+ labelled scenarios, safety and failure tests |
| 10 | Release | Docker setup, demo script, README, deploy/recording |

## Daily working rhythm

- 15 minutes: confirm the day's acceptance criteria.
- 2–3 focused implementation blocks.
- 30 minutes: tests and manual regression.
- 10 minutes: update README/decision log and commit working code.

## Scope cuts if time slips

Cut in this order:

1. Fancy charts and animations.
2. Vector search; use SQL and basic text search.
3. PDF OCR; use a text-based sample invoice or pre-extracted sample values, clearly disclosed.
4. Hosted deployment; demo locally with a screen recording.
5. Multiple action types; keep one supplier follow-up task.

Do not cut evidence references, approval enforcement, deterministic calculation tests or clear labels for simulated data.
