# Project Brief — OpsBridge

## Product concept

**OpsBridge** is an evidence-driven Enterprise Operations Intelligence Agent. It connects operational data that usually lives in separate systems and helps an operations team find, understand and respond to supply-chain exceptions.

## Elevator pitch

OpsBridge connects inventory, orders, purchase orders, supplier updates and invoices. It detects operational risks, correlates the underlying records, explains each finding with source evidence and prepares controlled actions for human approval.

## Initial customer/problem

- **Target organisation:** small-to-mid-sized distributor or manufacturer with fragmented operations data.
- **Primary user:** supply-chain / procurement / operations manager.
- **Secondary user:** finance/accounts-payable analyst.
- **Pain:** teams manually reconcile spreadsheets, ERP exports, supplier emails and invoices to discover delivery risks and billing mismatches.
- **Cost of the pain:** delayed fulfilment, avoidable manual investigation, missed supplier follow-ups and payment discrepancies.

## First use case

Supply-chain exception management for one SKU / purchase order:

1. Detect that committed demand exceeds available inventory.
2. Retrieve the incoming purchase order and supplier's revised ETA.
3. Connect the delay to customer orders that may be affected.
4. Compare the supplier invoice unit price with the approved purchase order.
5. Explain the finding with exact source records and calculations.
6. Draft a supplier escalation and create a procurement follow-up after approval.

## Differentiation

OpsBridge is not positioned as a general chatbot. Its differentiators are:

- Cross-system correlation by business identifiers (SKU, PO ID, supplier ID, invoice ID, order ID).
- Deterministic exception detection and calculations, with an LLM used for interpretation and explanation.
- Evidence-backed findings: every claim links to a source record or a reproducible calculation.
- A controlled action lifecycle: proposed → approved/rejected → executed/failed.
- Visible audit trail and connector failure handling.

## Success definition for the showcase

A reviewer can watch one complete workflow, inspect the evidence behind the result, reject or approve an action, and see the audit trail. The demo does not require production integrations or autonomous write access.

## Explicit assumptions

- Initial data is synthetic and seeded for a repeatable demo.
- Connector implementations are local/simulated adapters, not claims of live SAP/Oracle/Gmail integrations.
- The first release supports one organisation and one currency (INR) for the demo scenario.
- Time windows use the business timezone configured by the demo (Asia/Kolkata).
