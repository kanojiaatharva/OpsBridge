# API Contract — OpsBridge MVP

Base path: `/api/v1`  
Content type: `application/json`  
All IDs are opaque strings. Dates use ISO 8601 (`YYYY-MM-DD`); timestamps use ISO 8601 with timezone.

## Starter endpoint

### `GET /health`

Returns application health. This exists in the starter scaffold and is not a full dependency/readiness check.

```json
{
  "status": "ok",
  "service": "opsbridge-api",
  "version": "0.1.0"
}
```

## Planned MVP endpoints

### `GET /overview`

Returns high-level KPI counts and last refresh time.

### `GET /exceptions`

Query parameters: `status`, `type`, `severity`, `sku`, `limit`, `offset`.

Example response:

```json
{
  "items": [
    {
      "exception_id": "EXC-STOCK-DOCK-204",
      "type": "STOCK_SHORTAGE",
      "severity": "high",
      "status": "open",
      "entity_refs": ["DOCK-204", "SO-5001", "SO-5002"],
      "summary": "Open demand exceeds available inventory by 24 units.",
      "evidence_ids": ["EV-INV-001", "EV-ORD-001"]
    }
  ],
  "total": 1
}
```

### `POST /investigations`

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

### `POST /actions`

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

### `POST /actions/{action_id}/decision`

Request:

```json
{
  "decision": "approve",
  "comment": "Reviewed against PO-1042 and supplier update."
}
```

Only an authenticated user with the required role may approve. The backend verifies action status and authorisation. The client cannot pass `approved_by` or set `executed` directly.

### `POST /actions/{action_id}/execute`

Executes an approved action against the sandbox adapter only. Enforce idempotency and record the resulting sandbox reference.

### `GET /audit-logs`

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
