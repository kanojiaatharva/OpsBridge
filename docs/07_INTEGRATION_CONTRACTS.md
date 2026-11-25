# Integration Contracts

## Purpose

The MVP uses simulated/local connectors while establishing stable interfaces that can later be implemented by real enterprise integrations. The UI and agent should not care whether a record came from a CSV seed, a mock ERP endpoint or a live connector.

## Connector interface (conceptual)

Each adapter should expose:

- `source_name`: stable connector identifier.
- `health_check()`: `healthy | degraded | unavailable` plus a safe diagnostic.
- `fetch_*()` methods: typed records, source IDs and retrieval metadata.
- `write_*()` methods only where explicitly supported; initial writes target the local sandbox.
- Consistent error objects: `code`, `message`, `retryable`, `correlation_id`.

## MVP connector matrix

| Source | MVP implementation | Future real implementation |
|---|---|---|
| ERP / inventory | CSV seed + local REST adapter | SAP / Oracle / Dynamics / custom ERP |
| Sales & purchase orders | CSV seed + local database adapter | ERP / procurement platform |
| Supplier email | JSON seed records | Gmail / Microsoft Graph / shared mailbox |
| Invoice | sample file + extracted fields | AP inbox / OCR or document AI pipeline |
| Follow-up task | local sandbox task table | Jira / ServiceNow / ERP task API |

## Canonical event/record metadata

Every ingested record should preserve:

```json
{
  "source_system": "mock_erp",
  "source_record_id": "PO-1042",
  "ingested_at": "2026-11-25T10:30:00+05:30",
  "source_updated_at": "2026-11-25T10:10:00+05:30",
  "connector_status": "success"
}
```

## Resilience requirements

- Set connection and request timeouts for real connectors.
- Retry only transient, idempotent reads with bounded backoff.
- Do not retry non-idempotent writes blindly.
- Use idempotency keys for sandbox actions.
- Surface stale-data timestamps and partial connector failures.
- Do not turn connector failure into an empty dataset or a “no risk” conclusion.
- Log correlation IDs, not full sensitive document bodies or API secrets.

## Integration demo wording

Say “simulated ERP connector backed by a local dataset” rather than “integrated with SAP” unless a real, verified SAP connector exists. The adapter design demonstrates integration readiness without overstating what has been built.
