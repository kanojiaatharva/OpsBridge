# Four-Minute Showcase Demo Script

## Setup before the audience arrives

- Reset the demo database and load `data/sample/`.
- Verify sample data validation passes.
- Verify the dashboard shows the seeded operational exceptions.
- Keep the LLM in working mode, but have mock-mode output or a short recording ready as a fallback.
- Ensure every screen labels the company and records as synthetic/simulated.
- Open the dashboard and the `DOCK-204` exception detail in separate tabs.

## 0:00–0:35 — Problem

“Operations teams often have inventory, orders, purchase orders, supplier updates and invoices spread across different systems. Finding the problem is only half the work; an operator still has to correlate records, understand the cause and decide what to do. OpsBridge is an evidence-driven operations agent designed for that workflow.”

## 0:35–1:05 — Command Center

Show counts for at-risk orders, supplier delays, stock shortages and invoice mismatches.

Say: “This is seeded demo data from a fictional distributor. These exceptions are generated from explicit rules, not invented by the language model.”

## 1:05–2:15 — Investigate

Ask: “Which customer orders are at risk over the next 72 hours? Explain why and show the evidence.”

Show the tool trace or activity timeline:

- Read inventory for `DOCK-204`.
- Read open customer orders.
- Retrieve `PO-1042`.
- Retrieve the supplier update.
- Compare `INV-882` against the PO.

Point out the 18 available units, 42 committed units, the 29 November revised ETA, and the ₹50/unit price difference. Explain that the shortage and price variance are deterministic calculations and the model summarises the retrieved evidence.

## 2:15–3:15 — Controlled action

Ask OpsBridge to draft a supplier follow-up about the delayed PO and possible partial shipment.

Show the proposal in `PENDING` state. Explain that the model cannot send it. Approve it using the operator control and show a sandbox task/email record. Optionally reject another proposal to demonstrate the negative path.

## 3:15–4:00 — Engineering and close

“Three design choices matter here: first, integrations are behind adapters; second, calculations and policy checks are deterministic; third, the AI layer can investigate and recommend but cannot bypass the approval boundary. Each conclusion links back to evidence and every action is auditable.”

Close with: “The next step would be replacing the simulated connectors with a real ERP and email integration while preserving the same contracts and approval controls.”

## Common questions and honest answers

**Is this connected to SAP?**  
“No. The showcase uses a simulated ERP adapter and synthetic data. The adapter contract is designed so a real ERP implementation can replace it.”

**Does the model decide the stock shortage?**  
“No. Backend code calculates the shortage. The model helps interpret and explain the retrieved evidence.”

**Can it send supplier emails?**  
“Not in this MVP. It creates a pending draft and records a simulated action after approval.”

**How do you prevent hallucinations?**  
“We constrain the investigation to retrieved records, validate evidence IDs and schemas, keep calculations deterministic, and expose missing-source limitations. This reduces risk; it does not guarantee that an LLM can never be wrong.”

**Why not use multiple agents?**  
“For this bounded workflow, one orchestrator with typed tools is easier to test and audit. More agents would add coordination complexity without clear MVP value.”
