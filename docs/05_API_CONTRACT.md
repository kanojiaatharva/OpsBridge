# API Contract — OpsBridge MVP

Base path: `/api/v1`  
Content type: `application/json`  
All IDs are opaque strings. Dates use ISO 8601 (`YYYY-MM-DD`); timestamps use ISO 8601 with timezone.

## Implemented endpoints

The running API retains the legacy root health path and exposes the application endpoints under `/api/v1`.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Legacy process health |
| `GET` | `/api/v1/health` | Versioned health |
| `POST` | `/api/v1/login` | Create a signed demo session |
| `POST` | `/api/v1/seed/import` | Validate and idempotently import the bundled sample dataset |
| `POST` | `/api/v1/ingestion/import` | Alias for the bundled sample import |
| `GET` | `/api/v1/overview` | Operations metrics |
| `GET` | `/api/v1/exceptions` | Filter and list detected exceptions |
| `GET` | `/api/v1/exceptions/{exception_id}` | Exception details and source evidence |
| `POST` | `/api/v1/investigations` | Create an investigation |
| `GET` | `/api/v1/investigations/{investigation_id}` | Retrieve an investigation |
| `POST` / `GET` | `/api/v1/actions` | Create a pending proposal and list proposals |
| `GET` | `/api/v1/actions/{action_id}` | Retrieve a proposal |
| `POST` | `/api/v1/actions/{action_id}/decision` | Approve or reject a pending action |
| `POST` | `/api/v1/actions/{action_id}/execute` | Execute an approved action in the sandbox |
| `GET` | `/api/v1/audit-logs` | Read server-recorded audit events |

Most application routes require a bearer token from `/api/v1/login`. `operator` may decide and execute actions; `viewer` is read-only. Identity and role are derived from the signed session, not request-body fields. Demo credentials and authentication are for local demonstration only.

The dashboard uses `/api/v1/ingestion/import`; `/api/v1/seed/import` remains available for compatibility.

## Health endpoints

### `GET /health` and `GET /api/v1/health`

Returns process health; it is not a full dependency/readiness check.

```json
{
  "status": "ok",
  "service": "opsbridge-api",
  "version": "0.1.0"
}
```

### `GET /api/v1/overview`

Returns high-level KPI counts and last refresh time.

### `GET /api/v1/exceptions`

Query parameters: `status`, `type`, `severity`, `sku`, `limit`, `offset`.

Example response:

```json
{
  "items": [
    {
      "exception_id": "EXC-STOCK-DOCK-204",
      "type": "STOCK_SHORTAGE",
      "rule_id": "stock_shortage.v1",
      "severity": "high",
      "status": "open",
      "entity_refs": ["DOCK-204", "SO-5001", "SO-5002"],
      "summary": "Open demand exceeds available inventory by 24 units.",
      "evidence_ids": ["EV-INV-001", "EV-ORD-001"],
      "created_at": "2026-11-25T10:30:00+00:00",
      "updated_at": "2026-11-25T10:30:00+00:00"
    }
  ],
  "total": 1
}
```

### `POST /api/v1/investigations`

Request:

```json
{
  "question": "Which customer orders are at risk over the next 72 hours?",
  "time_horizon_hours": 72,
  "context": {"company_id": "NORTHSTAR-DEMO"}
}
```

Response shape (validate with Pydantic in implementation):

```json
{
  "investigation_id": "INVEST-0001",
  "status": "completed",
  "summary": "Two customer orders may be affected by a delayed inbound shipment.",
  "findings": [
    {
      "finding_id": "F-001",
      "claim": "The current DOCK-204 demand snapshot exceeds available inventory by 24 units.",
      "confidence": "high",
      "evidence_ids": ["EV-INV-001", "EV-ORD-001"],
      "calculation": {"available": 18, "open_demand": 42, "shortage": 24}
    }
  ],
  "limitations": ["The demo data does not model warehouse reservations."],
  "recommended_actions": ["Request a partial shipment or revised allocation from the supplier."]
}
```

### `POST /api/v1/actions`

Creates a **pending** action proposal. It does not execute anything.

```json
{
  "investigation_id": "INVEST-0001",
  "action_type": "DRAFT_SUPPLIER_EMAIL",
  "target_ref": "SUP-001",
  "payload": {
    "subject": "Urgent: revised ETA and partial shipment request for PO-1042",
    "body": "Please confirm whether a partial shipment is possible..."
  }
}
```

### `POST /api/v1/actions/{action_id}/decision`

Request:

```json
{
  "decision": "approve",
  "comment": "Reviewed against PO-1042 and supplier update."
}
```

Only an authenticated user with the required role may approve. The backend verifies action status and authorisation. The client cannot pass `approved_by` or set `executed` directly.

### `POST /api/v1/actions/{action_id}/execute`

Executes an approved action against the sandbox adapter only. Enforce idempotency and record the resulting sandbox reference.

### `GET /api/v1/audit-logs`

Filter by `action_id`, `actor_id`, `event_type` and time range.

## Error response convention

```json
{
  "error": {
    "code": "CONNECTOR_UNAVAILABLE",
    "message": "Supplier message source could not be reached.",
    "correlation_id": "req-abc123",
    "retryable": true
  }
}
```

## API implementation rules

- Validate all inbound requests and outbound model results with schemas.
- Use `409 Conflict` for invalid state transitions or repeated non-idempotent operations.
- Use `401/403` for missing/insufficient authorisation.
- Use `404` for unknown IDs; avoid exposing sensitive existence details where applicable.
- Never trust model-supplied user identity, approval status or permissions.
- Return source IDs and calculation inputs rather than only a prose summary.
