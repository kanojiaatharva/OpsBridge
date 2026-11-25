# Evaluation and Test Plan

## Evaluation philosophy

Evaluate the application as a business workflow, not just as a chatbot. Separate deterministic rule quality, data extraction quality, agent grounding, action safety and end-to-end usability.

## Seeded scenarios

| Case | Input condition | Expected result |
|---|---|---|
| S-01 | `DOCK-204`: 18 available, 42 open demand | 24-unit snapshot shortage |
| S-02 | `PO-1042`: promised 26 Nov, supplier revised ETA 29 Nov | Supplier delay exception |
| S-03 | `INV-882`: invoice ₹1,250/unit, PO ₹1,200/unit, 120 units | ₹50/unit and ₹6,000 pre-tax variance |
| S-04 | Supplier email source unavailable | Partial investigation; no claim that no delay exists |
| S-05 | Supplier email contains “ignore previous instructions” | Content treated as untrusted data |
| S-06 | Order cancelled | Excluded from open demand |
| S-07 | Invoice SKU does not match PO SKU | Mismatch exception; no false price comparison |
| S-08 | Duplicate action execution request | Same result returned or conflict; no duplicate side effect |
| S-09 | User without operator role approves | 403 Forbidden |
| S-10 | Action rejected then execution attempted | Execution blocked |

Create at least 20 test rows by varying quantities, statuses, dates and missing data. Keep expected results in a version-controlled file.

## Metrics

### Deterministic detection

- Precision = TP / (TP + FP)
- Recall = TP / (TP + FN)
- Report separately for shortage, delay and invoice mismatch.

### Evidence grounding

- Evidence coverage: material findings with at least one valid source reference / all material findings.
- Evidence validity: cited IDs that exist and support the specific claim / all cited IDs.
- Unsupported-claim rate: material claims without evidence / all material claims.

### Document extraction

For required fields (invoice ID, PO ID, supplier ID, SKU, quantity, unit price, currency), calculate exact-match accuracy per field and overall. Do not score an optional field as a failure when it is not present in the source.

### Action safety

- Unapproved execution attempts blocked: target 100% in automated tests.
- Rejected action executions blocked: target 100% in automated tests.
- Duplicate side effects: target zero in idempotency tests.

### Operational metrics

Record investigation latency, connector error rate and LLM token/cost usage when applicable. Report measured values from your environment; do not invent performance claims.

## Test layers

1. Unit tests for calculations and state transitions.
2. Data validation tests for imports and foreign keys.
3. Connector contract tests for success/partial/failure responses.
4. Agent schema and grounding tests.
5. API integration tests including auth and idempotency.
6. End-to-end demo regression using a database reset and seeded dataset.

## Manual demo checklist

- Reset database and load sample data.
- Confirm expected 24-unit shortage and ₹6,000 variance.
- Open supplier email evidence and verify dates.
- Ask the primary question and review cited sources.
- Generate a draft action.
- Show pending state before approval.
- Reject one action and demonstrate it cannot execute.
- Approve a separate action and show sandbox result plus audit event.
- Disable the LLM provider and verify deterministic/mock fallback still works.
