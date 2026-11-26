<p align="center">
  <img src="https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/SQLite%20|%20PostgreSQL-16-336791?logo=postgresql&logoColor=white" alt="Database" />
  <img src="https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/TailwindCSS-3.4-06B6D4?logo=tailwindcss&logoColor=white" alt="Tailwind" />
  <img src="https://img.shields.io/badge/License-Demo%2FMVP-orange" alt="License" />
</p>

# OpsBridge -- Enterprise Operations Intelligence Agent

> **Connect. Investigate. Decide. Act.**
>
> OpsBridge is an evidence-driven enterprise AI agent that connects inventory, customer orders, purchase orders, supplier communications, and invoices to **detect** operational exceptions, **investigate** them with traceable evidence, and prepare human-approved **actions** -- all in a single controlled workflow.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
  - [High-Level System Diagram](#high-level-system-diagram)
  - [Data Flow Pipeline](#data-flow-pipeline)
- [Tech Stack](#tech-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#1-backend-setup)
  - [Frontend Setup](#2-frontend-setup)
  - [PostgreSQL (Optional)](#3-postgresql-optional)
- [Demo Walkthrough](#demo-walkthrough)
- [Application Workflow](#application-workflow)
  - [End-to-End Pipeline](#end-to-end-pipeline)
  - [Detection Engine Rules](#detection-engine-rules)
  - [Investigation Flow](#investigation-flow)
  - [Action Lifecycle](#action-lifecycle)
- [Data Model](#data-model)
  - [Entity-Relationship Diagram](#entity-relationship-diagram)
  - [Database Tables](#database-tables)
- [API Reference](#api-reference)
  - [Endpoint Summary](#endpoint-summary)
  - [Authentication](#authentication)
  - [Key Request/Response Examples](#key-requestresponse-examples)
  - [Error Handling](#error-handling)
- [Sample Dataset](#sample-dataset)
  - [Seed Scenario: Northstar Components](#seed-scenario-northstar-components)
  - [Expected Calculations](#expected-calculations)
- [Frontend Dashboard](#frontend-dashboard)
  - [Pages and Navigation](#pages-and-navigation)
- [Testing](#testing)
- [Environment Configuration](#environment-configuration)
- [Design Principles](#design-principles)
- [Current Limitations](#current-limitations)
- [Documentation Index](#documentation-index)

---

## Overview

OpsBridge is a **local-first modular monolith** designed as a solo-buildable enterprise AI showcase. It demonstrates how deterministic business rules and AI-powered investigation can work together to surface supply-chain problems and prepare safe, auditable responses.

The application uses a fictional electronics distributor, **Northstar Components**, with synthetic data describing stock shortages, delayed purchase orders, and invoice discrepancies.

### What This MVP Demonstrates

| Capability | How It Works |
|---|---|
| **Integration** | Ingest structured CSV/JSON data via a simulated ERP connector |
| **Operational reasoning** | Detect stock shortages, delayed POs, and invoice/PO mismatches using deterministic rules |
| **AI investigation** | Structured mock investigator synthesizes evidence into traceable findings |
| **Safe action** | Prepare action proposals requiring human approval before sandbox execution |
| **Traceability** | Full audit trail for every state-changing operation |

---

## Key Features

- **Deterministic Exception Detection** -- Backend-calculated rules identify stock shortages, supplier delays, and invoice mismatches with full evidence chains
- **Evidence-First Investigation** -- Ask operational questions and receive structured findings backed by source records and calculations
- **Controlled Action Lifecycle** -- Proposed, Approved/Rejected, Executed pipeline with server-enforced approval gates
- **Operations Dashboard** -- Real-time overview with severity distribution, supplier performance, and at-risk order metrics
- **Role-Based Access** -- `operator` (full control) and `viewer` (read-only) with signed demo tokens
- **Append-Only Audit Trail** -- Every decision and execution is recorded with actor, timestamp, and state transition
- **Dual Database Support** -- SQLite for zero-config local development, PostgreSQL for production-like setups

---

## Architecture

### High-Level System Diagram

```mermaid
flowchart TD
    subgraph Client["Frontend - React + Vite"]
        UI["Dashboard UI"]
        API_CLIENT["Typed API Client"]
    end

    subgraph Server["Backend - FastAPI"]
        AUTH["Auth Middleware<br/>Signed Token Validation"]
        ROUTERS["API Routers<br/>authentication - core - investigations<br/>actions - audit"]
        SEED["Seed Service<br/>CSV/JSON Importer + Validator"]
        DETECT["Detection Engine<br/>Deterministic Rules"]
        EVIDENCE["Evidence Collector<br/>Source Linking"]
    end

    subgraph Data["Data Layer"]
        DB[("SQLite / PostgreSQL<br/>14 Tables")]
        FILES["Sample Data<br/>CSV + JSON Files"]
    end

    UI --> API_CLIENT
    API_CLIENT -->|"HTTP + Bearer Token"| AUTH
    AUTH --> ROUTERS
    ROUTERS --> SEED
    ROUTERS --> DETECT
    ROUTERS --> EVIDENCE
    SEED -->|"Read and Validate"| FILES
    SEED -->|"Persist"| DB
    DETECT -->|"Query and Write"| DB
    EVIDENCE -->|"Query and Write"| DB
    ROUTERS -->|"Query and Write"| DB

    style Client fill:#eef3ff,stroke:#4267b2,stroke-width:2px
    style Server fill:#f0faf5,stroke:#38a675,stroke-width:2px
    style Data fill:#fff8f0,stroke:#dba74f,stroke-width:2px
```

### Data Flow Pipeline

```mermaid
flowchart LR
    A["CSV/JSON<br/>Sample Files"] -->|"Import and Validate"| B["Database<br/>Canonical Records"]
    B -->|"Deterministic Rules"| C["Exception<br/>Detection"]
    C -->|"Evidence Linking"| D["Evidence<br/>Records"]
    D -->|"User Query"| E["Investigation<br/>Engine"]
    E -->|"Structured Findings"| F["Action<br/>Proposal"]
    F -->|"Human Decision"| G{"Approve<br/>or Reject"}
    G -->|"Approved"| H["Sandbox<br/>Execution"]
    G -->|"Rejected"| I["Closed"]
    H --> J["Audit<br/>Trail"]
    F --> J
    G --> J
```

---

## Tech Stack

### Backend

| Component | Technology | Purpose |
|---|---|---|
| Web Framework | **FastAPI** | Async API with auto-generated OpenAPI docs |
| ORM | **SQLAlchemy 2.0** | Mapped models with type-safe queries |
| Database | **SQLite** (default) / **PostgreSQL 16** | Persistent storage with FK enforcement |
| Validation | **Pydantic v2** | Request/response schema validation |
| Configuration | **pydantic-settings** + **python-dotenv** | Environment-based configuration |
| Auth | **Custom HMAC-SHA256** signed tokens | Lightweight demo authentication |
| Testing | **pytest** + **httpx** | Backend unit and integration tests |

### Frontend

| Component | Technology | Purpose |
|---|---|---|
| Framework | **React 18** | Component-based UI |
| Language | **TypeScript 5.7** | Type-safe frontend code |
| Build Tool | **Vite 6** | Fast HMR development server |
| Styling | **Tailwind CSS 3.4** + Custom CSS | Responsive enterprise dashboard |
| Data Fetching | **TanStack Query v5** | Server state management with caching |
| Routing | **React Router v6** | Client-side page navigation |
| Charts | **Recharts 2.15** | Severity distribution pie chart |
| Icons | **Lucide React** | Consistent iconography |
| Testing | **Vitest** + **Testing Library** + **jsdom** | Component and integration tests |

---

## Repository Structure

```
OpsBridge-mvp/
├── README.md                        # You are here
├── .env.example                     # Environment variable template
├── .gitignore                       # Git ignore rules
├── docker-compose.yml               # PostgreSQL container definition
├── Makefile                         # Development task shortcuts
│
├── backend/                         # FastAPI application
│   ├── requirements.txt             # Python dependencies
│   ├── pytest.ini                   # Test configuration
│   ├── opsbridge.sqlite3            # Auto-created SQLite database
│   ├── app/
│   │   ├── main.py                  # App entrypoint, CORS, middleware, lifespan
│   │   ├── auth.py                  # HMAC token generation, validation, RBAC
│   │   ├── database.py              # Engine, session factory, schema migrations
│   │   ├── models.py                # 14 SQLAlchemy ORM models
│   │   ├── schemas.py               # Pydantic request schemas
│   │   ├── utils.py                 # UTC timestamp helpers
│   │   ├── routers/
│   │   │   ├── authentication.py    # POST /login
│   │   │   ├── core.py              # Health, overview, exceptions, seed import
│   │   │   ├── investigations.py    # Investigation creation and retrieval
│   │   │   ├── actions.py           # Action CRUD, decision, execution
│   │   │   └── audit.py             # Audit log queries with filtering
│   │   └── services/
│   │       ├── seed.py              # Data import, validation, seeding pipeline
│   │       └── detection.py         # Deterministic exception detection engine
│   ├── sql/
│   │   └── 001_init.sql             # PostgreSQL schema DDL
│   └── tests/
│       ├── conftest.py              # Test fixtures (clean DB per test)
│       ├── test_health.py           # Health endpoint tests
│       └── test_workflow.py         # End-to-end workflow tests
│
├── frontend/                        # React + Vite application
│   ├── package.json                 # Dependencies and scripts
│   ├── vite.config.ts               # Vite + React plugin config
│   ├── tsconfig.json                # TypeScript configuration
│   ├── tailwind.config.js           # Tailwind CSS configuration
│   ├── postcss.config.js            # PostCSS pipeline
│   ├── index.html                   # HTML entry point
│   └── src/
│       ├── main.tsx                 # React DOM mount + providers
│       ├── App.tsx                  # All pages and components (~559 lines)
│       ├── types.ts                 # TypeScript interfaces
│       ├── styles.css               # Complete Tailwind + custom CSS
│       ├── vite-env.d.ts            # Vite type declarations
│       ├── test-setup.ts            # Test environment setup
│       ├── App.test.tsx             # UI integration tests
│       └── lib/
│           └── api.ts               # Typed HTTP client for all endpoints
│
├── data/sample/                     # Synthetic demo dataset
│   ├── suppliers.csv                # Supplier master data
│   ├── products.csv                 # Product/SKU catalogue
│   ├── inventory.csv                # Warehouse stock levels
│   ├── purchase_orders.csv          # Supplier purchase orders
│   ├── purchase_order_items.csv     # PO line items with pricing
│   ├── sales_orders.csv             # Customer order headers
│   ├── order_items.csv              # Customer order line items
│   ├── invoices.csv                 # Supplier invoice headers
│   ├── invoice_items.csv            # Invoice line items with pricing
│   ├── supplier_emails.json         # Simulated supplier communications
│   ├── INV-882.txt                  # Human-readable invoice sample
│   └── README.md                    # Dataset documentation
│
├── docs/                            # Product and engineering documentation
│   ├── 00_PROJECT_BRIEF.md          # Product concept and differentiation
│   ├── 01_PRD.md                    # Product Requirements Document
│   ├── 02_MVP_SCOPE_AND_ACCEPTANCE.md
│   ├── 03_ARCHITECTURE.md           # System architecture and principles
│   ├── 04_DATA_MODEL.md             # Entity definitions and calculations
│   ├── 05_API_CONTRACT.md           # API endpoints and schemas
│   ├── 06_AGENT_WORKFLOW.md         # Investigation and tool design
│   ├── 07_INTEGRATION_CONTRACTS.md
│   ├── 08_SECURITY_AND_GUARDRAILS.md
│   ├── 09_EVALUATION_AND_TEST_PLAN.md
│   ├── 10_DEMO_SCRIPT.md            # Four-minute showcase script
│   ├── 11_BUILD_PLAN.md             # Implementation timeline
│   ├── 12_DECISIONS_LOG.md          # Architectural decision records
│   └── 13_RISK_REGISTER.md          # Known risks and mitigations
│
└── scripts/
    └── validate_sample_data.py      # Dataset integrity checker
```

---

## Getting Started

### Prerequisites

| Tool | Minimum Version | Required? |
|---|---|---|
| **Python** | 3.10+ | Yes |
| **Node.js** | 20+ | Yes |
| **npm** | 10+ | Yes (included with Node.js) |
| **Docker** | Any | Only for PostgreSQL |

> **Note:** No LLM API key is needed. The MVP uses a deterministic mock investigation mode that works entirely offline.

### 1. Backend Setup

```powershell
# From the repository root
cd backend

# (Optional) Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Start the API server with hot-reload
uvicorn app.main:app --reload
```

The backend starts at **`http://127.0.0.1:8000`** and auto-creates `opsbridge.sqlite3`.

**Verify it's running:**

| URL | Purpose |
|---|---|
| `http://127.0.0.1:8000/health` | Process health check |
| `http://127.0.0.1:8000/api/v1/health` | Versioned API health |
| `http://127.0.0.1:8000/docs` | Interactive Swagger UI |
| `http://127.0.0.1:8000/redoc` | ReDoc API documentation |

### 2. Frontend Setup

Open a **second terminal**:

```powershell
# From the repository root
cd frontend

# Install dependencies (if node_modules is not present)
npm install

# Start the development server
npm run dev
```

The frontend starts at **`http://127.0.0.1:5173`**.

### 3. PostgreSQL (Optional)

To use PostgreSQL instead of SQLite:

```powershell
# From the repository root
Copy-Item .env.example .env
docker compose up -d postgres
```

The `.env` file sets `DATABASE_URL` to `postgresql+psycopg://opsbridge:opsbridge_local_only@localhost:5432/opsbridge`. The backend auto-loads the root `.env` file on startup.

---

## Demo Walkthrough

Once both servers are running, follow this guided walkthrough:

```mermaid
flowchart LR
    A["1. Sign In"] --> B["2. Import Data"]
    B --> C["3. Review Exceptions"]
    C --> D["4. Investigate"]
    D --> E["5. Create Action"]
    E --> F["6. Approve and Execute"]
    F --> G["7. Audit Trail"]
```

| Step | Action | Details |
|:---:|---|---|
| **1** | **Sign in** | Open `http://127.0.0.1:5173` -- username: `operator`, password: `operator` |
| **2** | **Import sample data** | Click **"Import sample data"** on the Overview page |
| **3** | **Review exceptions** | Navigate to **Exceptions** -- see stock shortages, supplier delays, invoice mismatches |
| **4** | **Run investigation** | Go to **Investigate** -- click the suggested 72-hour order risk query -- click **Investigate** |
| **5** | **Create action** | In the investigation results, click **"Create supplier follow-up"** |
| **6** | **Approve and execute** | Go to **Action center** -- **Approve** the pending proposal -- **Execute** in sandbox |
| **7** | **Inspect audit trail** | Navigate to **Audit trail** -- review the complete decision and execution history |

### Demo Accounts

| Username | Password | Role | Permissions |
|---|---|---|---|
| `operator` | `operator` | Operator | Import data, investigate, create/approve/execute actions |
| `viewer` | `viewer` | Viewer | Read-only access to all dashboards |

---

## Application Workflow

### End-to-End Pipeline

```mermaid
flowchart TD
    subgraph INGEST["1. Data Ingestion"]
        CSV["CSV Files<br/>(9 files)"] --> VALIDATE["Schema Validation<br/>FK Checks - Type Checks"]
        JSON["JSON Files<br/>(supplier emails)"] --> VALIDATE
        VALIDATE --> PERSIST["Persist to Database<br/>Idempotent Upsert"]
    end

    subgraph DETECT["2. Exception Detection"]
        PERSIST --> STOCK["Stock Shortage Rule<br/>demand > available"]
        PERSIST --> DELAY["Supplier Delay Rule<br/>revised_eta > promised"]
        PERSIST --> INVOICE["Invoice Mismatch Rule<br/>invoice_price != po_price"]
        STOCK --> EV1["Link Evidence"]
        DELAY --> EV2["Link Evidence"]
        INVOICE --> EV3["Link Evidence"]
    end

    subgraph INVEST["3. Investigation"]
        EV1 & EV2 & EV3 --> QUERY["User Question<br/>+ Time Horizon"]
        QUERY --> FINDINGS["Structured Findings<br/>with Calculations"]
        FINDINGS --> RISK["At-Risk Order<br/>Analysis"]
    end

    subgraph ACTION["4. Controlled Action"]
        RISK --> PROPOSE["Create Proposal<br/>(pending)"]
        PROPOSE --> DECIDE{"Operator Decision"}
        DECIDE -->|"Approve"| EXECUTE["Sandbox Execution<br/>(simulated)"]
        DECIDE -->|"Reject"| CLOSED["Rejected<br/>(terminal)"]
        EXECUTE --> AUDIT["Audit Log Entry"]
        PROPOSE --> AUDIT
        DECIDE --> AUDIT
    end

    style INGEST fill:#e8f4fd,stroke:#3b82f6
    style DETECT fill:#fef3c7,stroke:#f59e0b
    style INVEST fill:#ecfdf5,stroke:#10b981
    style ACTION fill:#fce7f3,stroke:#ec4899
```

### Detection Engine Rules

The detection engine (`detection.py`) runs three deterministic rules after every data import:

| Rule ID | Exception Type | Trigger Condition | Severity | Evidence Sources |
|---|---|---|---|---|
| `stock_shortage.v1` | `STOCK_SHORTAGE` | `open_demand > available_qty` for any SKU | High | Inventory records + open order items |
| `supplier_delay.v1` | `SUPPLIER_DELAY` | `revised_eta > promised_arrival` on a PO | High | PO record + supplier email with parsed date |
| `invoice_mismatch.v1` | `INVOICE_MISMATCH` | `invoice_unit_price != po_unit_price` or quantity differs | Medium | Invoice line item + PO line item |

**How each rule calculates:**

```
STOCK SHORTAGE:
  available    = SUM(inventory.available_qty) WHERE sku = X
  open_demand  = SUM(order_items.quantity)    WHERE sku = X AND order.status IN (open, confirmed, processing)
  shortage     = MAX(0, open_demand - available)
  -> Exception created when shortage > 0

SUPPLIER DELAY:
  promised     = purchase_order.promised_arrival
  revised_eta  = parsed from supplier_email.body OR purchase_order.revised_eta
  delay_days   = revised_eta - promised
  -> Exception created when revised_eta > promised_arrival

INVOICE MISMATCH:
  po_price     = purchase_order_item.unit_price
  inv_price    = invoice_item.unit_price
  variance     = inv_price - po_price
  total        = variance x MIN(invoice_qty, po_qty)
  -> Exception created when variance != 0 OR quantity differs
```

### Investigation Flow

```mermaid
stateDiagram-v2
    [*] --> QuestionReceived : User submits question
    QuestionReceived --> ExceptionScan : Retrieve all open exceptions
    ExceptionScan --> FindingGeneration : Build structured findings per exception
    FindingGeneration --> OrderRiskAnalysis : Cross-reference delays x shortages x orders
    OrderRiskAnalysis --> ResultAssembly : Compile findings + at-risk orders + limitations
    ResultAssembly --> Persisted : Save investigation to database
    Persisted --> [*] : Return to user

    note right of FindingGeneration
        Each finding includes:
        - Typed claim
        - Confidence level
        - Evidence IDs
        - Calculation inputs
    end note

    note right of OrderRiskAnalysis
        Flags orders where:
        - SKU has shortage
        - Inbound PO is delayed
        - required_by < revised_eta
    end note
```

### Action Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending : POST /actions
    Pending --> Approved : POST /actions/{id}/decision (approve)
    Pending --> Rejected : POST /actions/{id}/decision (reject)
    Approved --> Executed : POST /actions/{id}/execute
    Rejected --> [*] : Terminal state
    Executed --> [*] : Terminal state

    note right of Pending
        Created by any authenticated user.
        Recorded in audit log as ACTION_PROPOSED.
    end note

    note right of Approved
        Only operator role can approve.
        Records ACTION_APPROVED in audit.
    end note

    note left of Rejected
        Only operator role can reject.
        Records ACTION_REJECTED in audit.
        Cannot be reopened.
    end note

    note right of Executed
        Only operator can execute.
        Runs in sandbox mode only.
        Records ACTION_EXECUTED in audit.
        execution_result contains sandbox ref.
    end note
```

**Supported Action Types:**

| Action Type | Description | Payload Fields |
|---|---|---|
| `DRAFT_SUPPLIER_EMAIL` | Compose a supplier follow-up email draft | `subject`, `body` |
| `CREATE_FOLLOWUP_TASK` | Create a procurement follow-up task | `description`, `supplier_id`, `po_id` |

---

## Data Model

### Entity-Relationship Diagram

```mermaid
erDiagram
    SUPPLIER ||--o{ PURCHASE_ORDER : "receives"
    SUPPLIER ||--o{ INVOICE : "issues"
    SUPPLIER ||--o{ SUPPLIER_MESSAGE : "sends"
    PRODUCT ||--o{ INVENTORY : "stocked_as"
    PRODUCT ||--o{ ORDER_ITEM : "ordered_as"
    PRODUCT ||--o{ PURCHASE_ORDER_ITEM : "procured_as"
    PRODUCT ||--o{ INVOICE_ITEM : "billed_as"
    SALES_ORDER ||--|{ ORDER_ITEM : "contains"
    PURCHASE_ORDER ||--|{ PURCHASE_ORDER_ITEM : "contains"
    PURCHASE_ORDER ||--o{ INVOICE : "referenced_by"
    INVOICE ||--|{ INVOICE_ITEM : "contains"
    EXCEPTION ||--o{ EVIDENCE : "supported_by"
    INVESTIGATION ||--o{ ACTION_PROPOSAL : "proposes"
    ACTION_PROPOSAL ||--o{ AUDIT_LOG : "records"

    SUPPLIER {
        string supplier_id PK
        string name
        string email
        string status
    }
    PRODUCT {
        string sku PK
        string name
        string category
        string currency
    }
    INVENTORY {
        string inventory_id PK
        string sku FK
        string warehouse_id
        int available_qty
        datetime updated_at
    }
    SALES_ORDER {
        string order_id PK
        string customer_ref
        string status
        date required_by
    }
    ORDER_ITEM {
        string order_id PK_FK
        int line_number PK
        string sku FK
        int quantity
    }
    PURCHASE_ORDER {
        string po_id PK
        string supplier_id FK
        string status
        date promised_arrival
        date revised_eta
        string currency
    }
    PURCHASE_ORDER_ITEM {
        string po_id PK_FK
        int line_number PK
        string sku FK
        int quantity
        decimal unit_price
    }
    INVOICE {
        string invoice_id PK
        string supplier_id FK
        string po_id FK
        date invoice_date
        string currency
    }
    INVOICE_ITEM {
        string invoice_id PK_FK
        int line_number PK
        string sku FK
        int quantity
        decimal unit_price
    }
    EXCEPTION {
        string exception_id PK
        string exception_type
        string severity
        string status
        string rule_id
        json entity_refs
        json calculation
    }
    EVIDENCE {
        string evidence_id PK
        string exception_id FK
        string source_type
        string source_id
        text excerpt
        json metadata
    }
```

### Database Tables

| Table | Primary Key | Purpose | Key Relationships |
|---|---|---|---|
| `suppliers` | `supplier_id` | Supplier master data | purchase_orders, invoices, messages |
| `products` | `sku` | SKU catalogue | inventory, order_items, po_items, invoice_items |
| `inventory` | `inventory_id` | Current stock by warehouse | products (FK: sku) |
| `sales_orders` | `order_id` | Customer order headers | order_items |
| `order_items` | `(order_id, line_number)` | Customer order lines | sales_orders, products |
| `purchase_orders` | `po_id` | Supplier PO headers | suppliers, po_items, invoices |
| `purchase_order_items` | `(po_id, line_number)` | PO line items with pricing | purchase_orders, products |
| `invoices` | `invoice_id` | Supplier invoice headers | suppliers, purchase_orders |
| `invoice_items` | `(invoice_id, line_number)` | Invoice line items with pricing | invoices, products |
| `supplier_messages` | `message_id` | Supplier emails/communications | suppliers, purchase_orders |
| `exceptions` | `exception_id` | Detected operational issues | evidence |
| `evidence` | `evidence_id` | Source records backing exceptions | exceptions |
| `investigations` | `investigation_id` | Investigation runs with results | action_proposals |
| `action_proposals` | `action_id` | Proposed business actions | investigations, audit_logs |
| `audit_logs` | `audit_id` (auto-increment) | Append-only event log | Standalone |

---

## API Reference

**Base URL:** `http://127.0.0.1:8000`  
**API Prefix:** `/api/v1`  
**Content-Type:** `application/json`

### Endpoint Summary

| Method | Path | Auth | Role | Description |
|:---:|---|:---:|:---:|---|
| `GET` | `/health` | No | -- | Process health check |
| `GET` | `/api/v1/health` | Yes | Any | Versioned API health |
| `POST` | `/api/v1/login` | No | -- | Create signed demo session |
| `POST` | `/api/v1/ingestion/import` | Yes | Operator | Import and validate sample dataset |
| `POST` | `/api/v1/seed/import` | Yes | Operator | Alias for sample import |
| `GET` | `/api/v1/overview` | Yes | Any | Operations metrics and KPIs |
| `GET` | `/api/v1/exceptions` | Yes | Any | List exceptions (filterable) |
| `GET` | `/api/v1/exceptions/{id}` | Yes | Any | Exception detail with evidence |
| `POST` | `/api/v1/investigations` | Yes | Any | Create an investigation |
| `GET` | `/api/v1/investigations/{id}` | Yes | Any | Retrieve investigation result |
| `POST` | `/api/v1/actions` | Yes | Any | Create pending action proposal |
| `GET` | `/api/v1/actions` | Yes | Any | List action proposals |
| `GET` | `/api/v1/actions/{id}` | Yes | Any | Get action detail |
| `POST` | `/api/v1/actions/{id}/decision` | Yes | Operator | Approve or reject a pending action |
| `POST` | `/api/v1/actions/{id}/execute` | Yes | Operator | Execute an approved action (sandbox) |
| `GET` | `/api/v1/audit-logs` | Yes | Any | Query audit events (filterable) |

### Authentication

```bash
# 1. Obtain a token
curl -X POST http://127.0.0.1:8000/api/v1/login \
  -H "Content-Type: application/json" \
  -d '{"username": "operator", "password": "operator"}'

# Response:
# {
#   "access_token": "<signed_token>",
#   "token_type": "bearer",
#   "expires_in": 28800,
#   "user": {"actor_id": "operator", "role": "operator"}
# }

# 2. Use the token in subsequent requests
curl -H "Authorization: Bearer <signed_token>" \
  http://127.0.0.1:8000/api/v1/overview
```

Tokens are valid for **8 hours** and use HMAC-SHA256 signing.

### Key Request/Response Examples

<details>
<summary><strong>POST /api/v1/investigations</strong> -- Create Investigation</summary>

**Request:**
```json
{
  "question": "Which customer orders are at risk over the next 72 hours?",
  "time_horizon_hours": 72,
  "context": {"company_id": "NORTHSTAR-DEMO"}
}
```

**Response:**
```json
{
  "investigation_id": "INVEST-A1B2C3D4E5F6",
  "status": "completed",
  "summary": "2 customer orders may be affected by a delayed inbound shipment.",
  "findings": [
    {
      "finding_id": "F-001",
      "finding_type": "STOCK_SHORTAGE",
      "claim": "The current DOCK-204 demand snapshot exceeds available inventory by 24 units.",
      "confidence": "high",
      "evidence_ids": ["EV-DOCK-204-INV-INV-001", "EV-DOCK-204-SO-5001-1"],
      "calculation": {"sku": "DOCK-204", "available": 18, "open_demand": 42, "shortage": 24}
    }
  ],
  "at_risk_orders": [
    {"order_id": "SO-5001", "sku": "DOCK-204", "quantity": 20, "required_by": "2026-11-28", "revised_eta": "2026-11-29"}
  ],
  "limitations": ["The demo data does not model warehouse reservations, allocation, or order priority."],
  "recommended_actions": ["Request a partial shipment or revised allocation from the supplier."],
  "agent_mode": "mock_agent_mode"
}
```
</details>

<details>
<summary><strong>POST /api/v1/actions</strong> -- Create Action Proposal</summary>

**Request:**
```json
{
  "investigation_id": "INVEST-A1B2C3D4E5F6",
  "action_type": "DRAFT_SUPPLIER_EMAIL",
  "target_ref": "PO-1042",
  "payload": {
    "subject": "Follow-up requested for PO-1042",
    "body": "Hello,\n\nCould you please confirm the latest dispatch and arrival plan for PO-1042?\n\nThank you,\nNorthstar Components"
  }
}
```

**Response:**
```json
{
  "action_id": "ACT-A1B2C3D4E5F6",
  "status": "pending",
  "action_type": "DRAFT_SUPPLIER_EMAIL",
  "target_ref": "PO-1042",
  "payload": {"subject": "...", "body": "..."},
  "created_by": "operator",
  "approved_by": null,
  "execution_result": null,
  "created_at": "2026-11-26T10:00:00+00:00"
}
```
</details>

### Error Handling

All errors follow a consistent envelope:

```json
{
  "error": {
    "code": "UNAUTHENTICATED | FORBIDDEN | NOT_FOUND | INVALID_STATE | VALIDATION_ERROR",
    "message": "Human-readable error description.",
    "correlation_id": "req-abc123def456",
    "retryable": false
  }
}
```

| HTTP Status | Error Code | When |
|:---:|---|---|
| 401 | `UNAUTHENTICATED` | Missing or expired bearer token |
| 403 | `FORBIDDEN` | Insufficient role (viewer trying operator actions) |
| 404 | `NOT_FOUND` | Unknown entity ID |
| 409 | `INVALID_STATE` | Invalid state transition (e.g., executing a pending action) |
| 422 | `VALIDATION_ERROR` | Request schema mismatch |

---

## Sample Dataset

### Seed Scenario: Northstar Components

The `data/sample/` directory contains **synthetic** data for a fictional electronics distributor. All names, identifiers, quantities, and amounts are demo data.

| File | Records | Description |
|---|:---:|---|
| `suppliers.csv` | ~3 | Supplier master data |
| `products.csv` | ~5 | SKU catalogue (electronics components) |
| `inventory.csv` | ~5 | Warehouse stock levels |
| `purchase_orders.csv` | ~3 | Supplier purchase orders |
| `purchase_order_items.csv` | ~4 | PO line items with pricing |
| `sales_orders.csv` | ~4 | Customer orders (incl. one cancelled) |
| `order_items.csv` | ~4 | Order line items |
| `invoices.csv` | ~2 | Supplier invoices |
| `invoice_items.csv` | ~2 | Invoice line items |
| `supplier_emails.json` | ~2 | Simulated supplier emails |
| `INV-882.txt` | 1 | Human-readable invoice sample |

### Expected Calculations

The seed dataset is designed to trigger these three exceptions:

| Exception | Key Data | Calculation |
|---|---|---|
| **Stock shortage** (DOCK-204) | Available: 18 units, Open demand: 42 units (SO-5001: 20 + SO-5002: 22; SO-5003 cancelled: excluded) | Shortage = 42 - 18 = **24 units** |
| **Supplier delay** (PO-1042) | Promised arrival: 2026-11-26, Revised ETA: 2026-11-29 (from supplier email) | Delay = **3 days** |
| **Invoice mismatch** (INV-882) | PO unit price: INR 1,200; Invoice unit price: INR 1,250; Matched quantity: 120 | Variance = INR 50/unit x 120 = **INR 6,000** |

---

## Frontend Dashboard

### Pages and Navigation

```mermaid
flowchart LR
    LOGIN["Login Page"] --> OVERVIEW
    subgraph Dashboard["Authenticated Dashboard"]
        OVERVIEW["Overview<br/>KPIs - Severity Chart<br/>Supplier Performance<br/>Import Sample Data"]
        EXCEPTIONS["Exceptions Inbox<br/>Filterable List<br/>Search by SKU/PO/Order"]
        DETAIL["Exception Detail<br/>Rule ID - Calculation<br/>Entity Refs - Evidence"]
        INVESTIGATE["Investigation<br/>Question Input<br/>Findings - At-Risk Orders<br/>Create Supplier Follow-up"]
        ACTIONS["Action Center<br/>Proposal Cards<br/>Approve/Reject/Execute"]
        AUDIT["Audit Trail<br/>Filterable Event Log<br/>State Transitions"]
    end

    OVERVIEW --> EXCEPTIONS
    EXCEPTIONS --> DETAIL
    OVERVIEW --> INVESTIGATE
    INVESTIGATE --> ACTIONS
    ACTIONS --> AUDIT

    style Dashboard fill:#f8f9fb,stroke:#e7ebf1,stroke-width:2px
```

| Page | Route | Key Features |
|---|---|---|
| **Login** | `/` | Pre-filled demo credentials, branded sign-in card |
| **Overview** | `/overview` | Metric cards (open exceptions, at-risk orders, delayed POs, invoice discrepancies), severity pie chart, recent activity feed, supplier performance table, import button |
| **Exceptions** | `/exceptions` | Filter by type/severity/status, search by SKU/PO/order ID, sortable table |
| **Exception Detail** | `/exceptions/:id` | Rule ID, entity references, calculation inputs (JSON), linked evidence cards with metadata |
| **Investigate** | `/investigate` | Natural language question input, 72-hour time horizon, suggested query, structured findings with confidence levels, calculation boxes, evidence references, "Create supplier follow-up" button |
| **Action Center** | `/actions` | Proposal cards with draft message preview, approve/reject/execute controls, sandbox execution result display |
| **Audit Trail** | `/audit` | Chronological event table with actor, event type, state transitions, entity references |

---

## Testing

### Backend Tests

```powershell
cd backend
pytest -q
```

> **Note:** Tests use an in-memory SQLite database. The `conftest.py` fixture drops and recreates all tables around each test.

### Frontend Tests

```powershell
cd frontend
npm test          # Run once with Vitest
npm run build     # TypeScript check + production build
```

### Dataset Validation

```powershell
# From the repository root
python scripts/validate_sample_data.py
```

Checks FK integrity, arithmetic expectations, and prints the expected shortage and invoice variance.

### Makefile Shortcuts

| Command | Action |
|---|---|
| `make api` | Start the backend server |
| `make test` | Run backend tests |
| `make validate-data` | Validate sample dataset |
| `make frontend-install` | Install frontend dependencies |
| `make frontend-dev` | Start frontend dev server |
| `make frontend-build` | Build frontend for production |
| `make db-up` | Start PostgreSQL container |
| `make db-down` | Stop Docker Compose services |

---

## Environment Configuration

Copy `.env.example` to `.env` to customize. The backend loads `.env` from the repository root.

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./opsbridge.sqlite3` | Database connection string |
| `LLM_PROVIDER` | `mock` | Investigation provider mode (only `mock` is supported) |
| `OPENAI_API_KEY` | *(empty)* | Placeholder -- not wired in MVP |
| `GEMINI_API_KEY` | *(empty)* | Placeholder -- not wired in MVP |
| `OPSBRIDGE_AUTH_SECRET` | `opsbridge-local-demo-signing-key` | HMAC signing key for demo tokens |
| `OPSBRIDGE_OPERATOR_PASSWORD` | `operator` | Operator account password |
| `OPSBRIDGE_VIEWER_PASSWORD` | `viewer` | Viewer account password |
| `DEMO_TIMEZONE` | `Asia/Kolkata` | Display timezone for demo |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000/api/v1` | Frontend API target (set at build time) |

---

## Design Principles

| Principle | Implementation |
|---|---|
| **Deterministic core, probabilistic interface** | Business calculations and policy checks are code; LLM handles synthesis and drafting only |
| **Evidence before explanation** | Source records are retrieved first; the model never invents missing business context |
| **Least privilege** | Read tools are separated from write/action tools; LLM has no direct SQL or filesystem access |
| **Explicit state transitions** | No hidden "agent did something" -- every state change is visible and auditable |
| **Replaceable adapters** | Simulated connectors follow the same interface as future real ERP/email integrations |
| **Graceful degradation** | App demonstrates deterministic findings even without an LLM provider key |

---

## Current Limitations

| Area | Limitation |
|---|---|
| **Authentication** | Lightweight signed demo tokens, not production identity/SSO |
| **LLM Integration** | Deterministic mock mode only; OpenAI/Gemini adapters are placeholders |
| **ERP/Email** | Simulated/local connectors; no external messages are sent |
| **Supplier Performance** | Based on current seeded PO signals only; no historical on-time rate |
| **Order Risk** | Qualified as "may be at risk"; does not model reservations, allocation, or priority |
| **Multi-tenancy** | Single organization, single currency (INR) |
| **Deployment** | Local-first; no production deployment configuration included |

---

## Documentation Index

| Document | Description |
|---|---|
| [`docs/00_PROJECT_BRIEF.md`](docs/00_PROJECT_BRIEF.md) | Product concept, elevator pitch, differentiation |
| [`docs/01_PRD.md`](docs/01_PRD.md) | Full Product Requirements Document |
| [`docs/02_MVP_SCOPE_AND_ACCEPTANCE.md`](docs/02_MVP_SCOPE_AND_ACCEPTANCE.md) | MVP scope boundaries and acceptance criteria |
| [`docs/03_ARCHITECTURE.md`](docs/03_ARCHITECTURE.md) | System architecture, module layout, data flow |
| [`docs/04_DATA_MODEL.md`](docs/04_DATA_MODEL.md) | Entity definitions, relationships, calculation specs |
| [`docs/05_API_CONTRACT.md`](docs/05_API_CONTRACT.md) | API endpoints, schemas, error conventions |
| [`docs/06_AGENT_WORKFLOW.md`](docs/06_AGENT_WORKFLOW.md) | Investigation state machine, tool catalogue, prompting rules |
| [`docs/07_INTEGRATION_CONTRACTS.md`](docs/07_INTEGRATION_CONTRACTS.md) | Connector adapter interfaces |
| [`docs/08_SECURITY_AND_GUARDRAILS.md`](docs/08_SECURITY_AND_GUARDRAILS.md) | Security model and AI safety guardrails |
| [`docs/09_EVALUATION_AND_TEST_PLAN.md`](docs/09_EVALUATION_AND_TEST_PLAN.md) | Test strategy and evaluation criteria |
| [`docs/10_DEMO_SCRIPT.md`](docs/10_DEMO_SCRIPT.md) | Four-minute showcase script |
| [`docs/11_BUILD_PLAN.md`](docs/11_BUILD_PLAN.md) | Implementation timeline and milestones |
| [`docs/12_DECISIONS_LOG.md`](docs/12_DECISIONS_LOG.md) | Architectural decision records |
| [`docs/13_RISK_REGISTER.md`](docs/13_RISK_REGISTER.md) | Known risks and mitigation strategies |

---

<p align="center">
  <strong>OpsBridge MVP</strong> -- Synthetic Northstar Components records -- All integrations are simulated<br/>
  <sub>Built as a solo-developer enterprise AI showcase</sub>
</p>
