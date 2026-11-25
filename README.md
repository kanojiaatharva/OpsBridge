# OpsBridge — Enterprise Operations Intelligence Agent

> **Connect. Investigate. Decide. Act.**
>
> OpsBridge is a solo-buildable enterprise AI project that connects inventory, customer orders, purchase orders, supplier communications and invoices to detect operational exceptions, investigate them with evidence, and prepare human-approved actions.

This repository is the **MVP planning and starter pack**. It contains the product requirements, architecture, data/API contracts, agent workflow, safety rules, evaluation plan, demo script, sample synthetic data and a minimal FastAPI health-check scaffold.

## What the MVP demonstrates

1. **Integration:** ingest structured CSV/JSON data and expose a simulated ERP API.
2. **Operational reasoning:** detect stock shortages, delayed purchase orders and invoice/PO mismatches using deterministic rules.
3. **AI investigation:** use an LLM as a controlled synthesis layer over retrieved business evidence and approved tools.
4. **Safe action:** prepare an action proposal, require an authorised human approval, then execute only in a sandbox.
5. **Traceability:** show the records and calculations behind each finding and write an audit event for every state-changing action.

## The first demo scenario

The sample dataset describes a fictional electronics distributor, **Northstar Components**. SKU `DOCK-204` has 18 available units against 42 units of committed demand. Purchase order `PO-1042` for 120 units was expected on 26 November 2026, but a supplier email updates the expected arrival to 29 November 2026. Invoice `INV-882` lists ₹1,250 per unit while the purchase order lists ₹1,200 per unit.

All names, emails, identifiers, dates, quantities and amounts in `data/sample/` are synthetic demo data. They do not describe real businesses or transactions.

## Repository map

```text
opsbridge-mvp-starter/
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Makefile
├── docs/
│   ├── 00_PROJECT_BRIEF.md
│   ├── 01_PRD.md
│   ├── 02_MVP_SCOPE_AND_ACCEPTANCE.md
│   ├── 03_ARCHITECTURE.md
│   ├── 04_DATA_MODEL.md
│   ├── 05_API_CONTRACT.md
│   ├── 06_AGENT_WORKFLOW.md
│   ├── 07_INTEGRATION_CONTRACTS.md
│   ├── 08_SECURITY_AND_GUARDRAILS.md
│   ├── 09_EVALUATION_AND_TEST_PLAN.md
│   ├── 10_DEMO_SCRIPT.md
│   ├── 11_BUILD_PLAN.md
│   ├── 12_DECISIONS_LOG.md
│   └── 13_RISK_REGISTER.md
├── backend/
│   ├── requirements.txt
│   ├── app/main.py
│   ├── tests/test_health.py
│   └── sql/001_init.sql
├── frontend/README.md
├── data/sample/
│   ├── suppliers.csv
│   ├── products.csv
│   ├── inventory.csv
│   ├── purchase_orders.csv
│   ├── purchase_order_items.csv
│   ├── sales_orders.csv
│   ├── order_items.csv
│   ├── invoices.csv
│   ├── invoice_items.csv
│   └── supplier_emails.json
└── scripts/validate_sample_data.py
```

## Quick start

### 1. Requirements

- Python 3.10 or newer
- Docker Desktop / Docker Engine (optional, for PostgreSQL)
- Node.js LTS (when you start the frontend)
- An LLM API key is **not** required for the initial scaffold; start with deterministic tools and a mock agent response.

### 2. Start the backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/docs`.

### 3. Run the starter test

From the `backend/` directory:

```bash
pytest
```

### 4. Validate the sample dataset

From the repository root:

```bash
python scripts/validate_sample_data.py
```

The script checks key relationships and prints the sample scenario's expected shortage and invoice variance. It is a sanity check, not the application logic.

### 5. Start PostgreSQL (optional at this stage)

From the repository root:

```bash
docker compose up -d postgres
```

The database uses the `pgvector/pgvector` image so vector search can be added later. The SQL starter enables the extension but the MVP can initially use relational queries and PostgreSQL full-text search; do not add embeddings until there is a clear retrieval need.

## Recommended build order

1. Validate and load the synthetic dataset.
2. Implement the deterministic exception engine.
3. Add source-linked evidence records.
4. Add the agent's read-only tools and structured investigation output.
5. Add action proposals, approvals and sandbox execution.
6. Build the dashboard around the completed workflow.
7. Add LLM integration behind a provider adapter and evaluate it.

## Product boundaries

- This is a **demo/MVP**, not production ERP software.
- Use a simulated ERP and local sample files initially. Clearly label simulated integrations in the UI and demo.
- Never send real supplier emails or modify real business systems from the MVP.
- The LLM must not calculate authoritative quantities or prices. Use deterministic backend code for calculations.
- A model-generated recommendation is not an executed action. Approval and execution are separate, auditable states.

## Documentation guide

Start with `docs/00_PROJECT_BRIEF.md`, then read the PRD, MVP acceptance criteria and architecture. Keep the API and data model documents aligned with code as implementation progresses. The build plan includes both a three-day event-demo slice and a fuller ten-day MVP plan.
