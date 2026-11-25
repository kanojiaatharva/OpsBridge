# MVP Scope and Acceptance Criteria

## MVP principle

Build one complete, trustworthy workflow end-to-end. Do not attempt broad ERP coverage or autonomous procurement.

## Included

- One demo company and one seeded dataset.
- CSV/JSON import for suppliers, products, inventory, sales orders, order items, purchase orders, invoices and supplier emails.
- A simulated ERP read API over the local database.
- Invoice field parsing for the supplied sample format (text/PDF ingestion can be added; persist extracted values and source filename).
- Deterministic rules for stock shortage, supplier ETA delay and invoice/PO mismatch.
- Evidence references for each exception.
- One operations investigation workflow with read-only tools.
- A structured recommendation and a proposed supplier email/follow-up task.
- Human approval/rejection and sandbox-only execution.
- Audit log for action state transitions.
- Dashboard, exceptions list and investigation detail view.

## Excluded

- Live supplier communications or payments.
- Live third-party enterprise integrations.
- Fine-tuning or training a model.
- General-purpose autonomous browsing.
- Forecasting, optimisation and complex multi-echelon planning.
- Unsupervised agent-to-agent messaging.

## Minimum user-facing screens

1. **Overview:** counts of open exceptions, at-risk orders, delayed POs and invoice mismatches.
2. **Exceptions:** filterable list with severity, SKU/PO/order and status.
3. **Investigation:** question input, structured summary, facts, calculations and clickable evidence.
4. **Action Center:** proposed message/task with Approve and Reject controls.
5. **Audit Trail:** actor, timestamp, action, approval decision and execution result.

## Acceptance criteria

### Data and integrations
- [ ] Sample data imports without manual edits.
- [ ] Foreign-key relationships resolve; orphan records are surfaced as validation errors.
- [ ] Re-importing the same seed data is idempotent or has a documented reset procedure.
- [ ] Every connector indicates success, partial success or failure; failed data is not silently treated as zero.

### Detection
- [ ] Stock-shortage rule uses available stock and open demand only; cancelled/closed orders are excluded.
- [ ] Supplier-delay rule compares revised ETA with the defined required/committed date and records both dates.
- [ ] Invoice/PO comparison checks matching SKU, quantity and unit price; taxes/freight are not silently mixed into unit-price comparisons.
- [ ] Each finding stores a rule ID, calculation inputs and source record IDs.

### Agent
- [ ] Agent can answer the primary 72-hour risk question for the seeded scenario.
- [ ] Agent uses tools for data retrieval; it does not guess quantities, dates or prices from prompt context.
- [ ] Output follows a validated JSON schema.
- [ ] Material statements include evidence IDs; unsupported statements are marked uncertain or omitted.
- [ ] If a required connector/tool fails, the agent reports incomplete investigation.

### Actions and safety
- [ ] Model can propose, but cannot directly execute, an action.
- [ ] Approval is checked by backend code, not trusted from an LLM response or client-only state.
- [ ] Rejecting an action prevents execution.
- [ ] Duplicate approval/execution requests are idempotent.
- [ ] Sandbox execution creates a task or records a simulated email; it never contacts a real supplier.
- [ ] Every transition is written to the audit log.

### Demo quality
- [ ] A new reviewer can understand the problem and outcome within four minutes.
- [ ] The seeded scenario produces consistent results after resetting the database.
- [ ] The UI labels synthetic data and simulated integrations clearly.
- [ ] A backup screen recording or scripted JSON output exists in case network/LLM service fails.
