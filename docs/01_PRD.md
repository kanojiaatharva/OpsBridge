# Product Requirements Document (PRD) — OpsBridge

**Status:** MVP definition  
**Version:** 0.1  
**Product owner / builder:** Solo developer  
**Primary release:** Showcase MVP

## 1. Summary

OpsBridge helps operations teams detect and investigate supply-chain exceptions across fragmented business records. The MVP ingests synthetic ERP-style CSV/JSON records, extracts invoice fields from a sample document, analyses supplier messages, identifies risks using deterministic rules, and uses an AI layer to create an evidence-backed explanation and propose a human-approved follow-up action.

## 2. Problem statement

Operations teams often need to combine information from inventory, sales orders, purchase orders, supplier communications and invoices before they can answer basic questions such as: “Which customer orders are at risk, why, and what should we do?” This manual reconciliation is slow and error-prone. Generic chatbots cannot reliably correlate structured records, compute business quantities or safely update systems.

## 3. Goals

1. Give users one operational view of exceptions from multiple data sources.
2. Identify inventory shortages, supplier delivery delays and invoice/PO price mismatches.
3. Show evidence and transparent calculations behind each finding.
4. Let users ask a natural-language question about the seeded data and receive a structured answer.
5. Generate a draft supplier escalation or follow-up task.
6. Require user approval before any write action and record the outcome in an audit log.
7. Make the full scenario reproducible locally for a technical showcase.

## 4. Non-goals

- Live SAP, Oracle, Microsoft Dynamics, Gmail or Slack integrations in the initial MVP.
- Autonomous purchasing, payments, invoice approval or external email sending.
- Predictive demand forecasting or optimisation across multiple warehouses.
- Multi-tenant SaaS, enterprise SSO, complex RBAC or production compliance certification.
- A multi-agent swarm. One orchestrator with a small set of explicit tools is enough.
- Perfect general-purpose document understanding. The MVP focuses on known invoice fields and defined formats.

## 5. Personas and primary jobs

### Persona A — Operations manager

Needs to identify customer orders that are at risk and understand the cause quickly. Wants an actionable recommendation with evidence.

### Persona B — Procurement analyst

Needs to see supplier delays, compare promised and revised delivery dates, and prepare follow-up messages.

### Persona C — Accounts-payable analyst

Needs to compare invoice quantities/prices against the approved purchase order before escalating discrepancies.

## 6. Primary user journey

1. User opens the Operations Command Center.
2. App loads the seeded business records and latest detection results.
3. User opens an exception or asks: “Which orders are at risk over the next 72 hours?”
4. Backend retrieves relevant orders, inventory, PO, supplier email and invoice records.
5. Deterministic services calculate shortage and price variance.
6. Agent produces a structured investigation with evidence references, impact and recommendation.
7. User opens a proposed supplier follow-up action and reviews its content.
8. User approves or rejects it.
9. If approved, the sandbox action is executed; an audit event is stored.

## 7. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Import the supplied CSV and JSON datasets | Must |
| FR-02 | Maintain suppliers, products, inventory, orders, POs and invoices in a relational model | Must |
| FR-03 | Detect available-stock shortage against open committed demand | Must |
| FR-04 | Detect a PO whose revised ETA is later than its required/committed date | Must |
| FR-05 | Detect invoice unit-price or quantity mismatches against its PO | Must |
| FR-06 | Link each exception to its source records and calculation inputs | Must |
| FR-07 | Provide an investigation endpoint that returns structured findings | Must |
| FR-08 | Use an LLM to summarise retrieved evidence, if configured; support deterministic mock mode | Must |
| FR-09 | Create a draft supplier email or follow-up task | Must |
| FR-10 | Require authenticated approval before executing a write action | Must |
| FR-11 | Record action proposal, decision, executor and outcome in an audit log | Must |
| FR-12 | Display dashboard KPIs and an exception list | Must |
| FR-13 | Handle missing/failed connector data without inventing a conclusion | Must |
| FR-14 | Provide a source/evidence panel in the UI | Should |
| FR-15 | Export an investigation report as JSON or Markdown | Could |

## 8. Non-functional requirements

- **Reliability:** deterministic calculation services should produce repeatable results for the same input dataset.
- **Traceability:** every exception must have source references or an explicit “insufficient evidence” status.
- **Safety:** model output cannot directly execute writes; writes require server-side approval checks.
- **Usability:** the core investigation should be understandable in a four-minute demo.
- **Latency:** for the small local dataset, the deterministic investigation should feel interactive; record measured latency rather than claiming a target without measurement.
- **Maintainability:** connectors, rules, agent orchestration and API routes must be separate modules.

## 9. Showcase acceptance scenario

Given the sample records:

- `DOCK-204` inventory available quantity = 18.
- Open customer demand = 42 units.
- `PO-1042` is expected on 26 Nov 2026 but supplier communication revises ETA to 29 Nov 2026.
- `INV-882` invoice unit price = ₹1,250 while PO unit price = ₹1,200.

When the user asks which orders are at risk:

- The system identifies an apparent 24-unit shortfall against the supplied demand snapshot.
- It reports the revised PO ETA and cites the supplier email record.
- It identifies a ₹50 per-unit invoice price variance; for 120 units this is ₹6,000 before taxes/other charges, based on the sample fields.
- It distinguishes facts from inference and calls out any missing information.
- It proposes a supplier follow-up action but does not execute until approved.

## 10. Product success metrics

Measure on a labelled test set rather than relying on subjective demo impressions:

- Exception precision and recall by exception type.
- Correct linkage of exceptions to supporting records.
- Invoice field extraction exact-match accuracy for required fields.
- Percentage of material claims with valid evidence references.
- Percentage of unapproved write attempts blocked.
- End-to-end investigation latency and token/cost usage if an LLM is enabled.

## 11. Open questions for post-MVP

- Which ERP and ticketing systems should be prioritised for real connectors?
- Should supplier communications be ingested from email, shared mailboxes or a procurement portal?
- Which approval policies vary by value, supplier risk or business unit?
- How should the product handle partial shipments, substitutions and multi-warehouse allocations?
