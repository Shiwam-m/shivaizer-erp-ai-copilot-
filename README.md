# Shivaizer ERP AI Copilot (Multi-Tenant & RBAC)

A security-first, multi-tenant **ERP AI Copilot** prototype built with **Angular 19**, **Java Spring Boot**, **Python FastAPI**, and **MySQL 8.0** (database-per-client isolation). The system turns natural-language questions across **Sales, Purchases, Vendors, Inventory, and BOMs** into grounded analytics while enforcing zero-trust tenant isolation, role-based access control, AST-level SQL validation, and full auditability.

---

## Key Features

- **Database-Per-Tenant Isolation:** Dedicated MySQL 8.0 databases per client (`shivaizer_tenant_alpha` and `shivaizer_tenant_beta`), routed dynamically via Spring `AbstractRoutingDataSource` and queried by FastAPI using least-privilege read-only accounts (`copilot_alpha`, `copilot_beta`).
- **Zero-Trust Identity & Spoof Protection:** Stateless HS256 JWT authentication in Spring Boot; client-supplied `X-Tenant-Id` or `X-Role` header tampering is rejected (`403`) and logged. Internal Spring-to-FastAPI calls require an HMAC-SHA256 `X-Service-Auth` token.
- **Backend-Enforced RBAC & Column Masking:** Distinct permissions for `ADMIN`, `SALES`, `PURCHASE`, and `VIEWER` enforced across Spring REST APIs, FastAPI tool routing, Schema RAG context filtering, and SQL validation (stripping `unit_cost`, `selling_price`, `gstin`, `credit_limit` by role).
- **Prompt & SQL Safety Guardrails:** Pre-LLM `PromptGuard` blocks instruction overrides, secret extraction, and cross-tenant probes; `sqlglot` MySQL AST validation restricts execution to single `SELECT` queries over permitted tenant tables (`LIMIT <= 200`, no `UNION`, `SLEEP`, `INTO OUTFILE`, or `information_schema`).
- **Hybrid AI + Statistical Analytics:** Combines LangGraph tool calling and role-scoped Schema RAG with `pandas`/`numpy` engines for 12-month sales trends (MoM growth & z-score anomaly spikes), Delhi NCR vendor search, burn-rate stockout forecasting, and BOM explosion.
- **Pluggable LLM Provider Chain:** Supports `Azure OpenAI`, local `Ollama` (`llama3.1:latest`), and a deterministic guarded fallback (`LLM_MODE=auto | azure | ollama | deterministic`) so everything runs with or without cloud keys.
- **Report-Style Angular Dashboard & Audit Trail:** Interactive charts, KPI cards, ERP module explorer tabs, live Zero-Trust Security Trace sidebar, and tenant-scoped `audit_logs`.

---

## Architecture & Security Flow

```mermaid
flowchart TD
    User((ERP User)) --> UI["Angular 19 Dashboard (:4200)"]
    UI -->|Bearer JWT| Gateway["Java Spring Boot Gateway (:8080)"]
    Gateway -->|Auth & Audit| ControlDB[("MySQL: shivaizer_control")]
    Gateway -->|"/api/erp/* (AbstractRoutingDataSource)"| TenantDBs[("MySQL Tenant DBs (Alpha / Beta)")]
    Gateway -->|"POST /internal/v1/copilot/query (HMAC X-Service-Auth)"| AI["Python FastAPI AI Service (:8000)"]
    AI --> PGuard{"PromptGuard & RBAC Intent Gate"}
    PGuard -->|Blocked| UI
    PGuard -->|Allowed| RAG["Role-Scoped Schema RAG"]
    RAG --> Agent["LangGraph Agent (Azure OpenAI / Ollama / Fallback)"]
    Agent --> Stats["Python Analytics (Trends, Stockout, BOM)"]
    Agent --> SQLGuard{"sqlglot AST Validator"}
    SQLGuard -->|Rejected| UI
    SQLGuard -->|"Read-Only Pool (copilot_alpha / copilot_beta)"| TenantDBs
```

---

## Project Structure

```text
├── ai-service/                        # Python 3.13 FastAPI AI & Security Service (:8000)
│   ├── app/
│   │   ├── ai/
│   │   │   ├── analytics.py           # Hybrid SQL + Pandas/NumPy analytics & forecasting
│   │   │   ├── copilot.py             # LangGraph agent (Azure OpenAI, Ollama, deterministic fallback)
│   │   │   └── schema_rag.py          # Role-scoped schema & business glossary retriever
│   │   ├── security/
│   │   │   ├── internal_auth.py       # HMAC-SHA256 X-Service-Auth verification
│   │   │   ├── prompt_guard.py        # Prompt-injection & cross-tenant probe detector
│   │   │   ├── rbac.py                # Role allowlists, tool gating & column masking
│   │   │   └── sql_guard.py           # sqlglot MySQL AST validator (SELECT-only, LIMIT 200)
│   │   ├── config.py                  # Settings loader & tenant DB registry
│   │   ├── db_router.py               # Per-tenant read-only MySQL connection pools
│   │   ├── main.py                    # FastAPI routes (/health, /internal/v1/copilot/*)
│   │   └── models.py                  # Pydantic contracts & SecurityTrace schema
│   ├── tests/
│   │   └── test_security_and_copilot.py  # 36 automated security, isolation & analytics tests
│   └── requirements.txt
├── backend-spring/                    # Java Spring Boot API Gateway (:8080)
│   ├── src/main/java/com/shivaizer/copilot/
│   │   ├── config/                    # TenantContext & AbstractRoutingDataSource
│   │   ├── controller/                # Auth, ERP, Copilot proxy & Audit REST controllers
│   │   ├── security/                  # JWT filter, spoof guard, RBAC & HMAC signer
│   │   └── service/                   # BCrypt auth, ERP queries, audit logging & AI proxy
│   ├── src/test/java/com/shivaizer/copilot/
│   │   └── SecurityAndRbacIntegrationTest.java  # 7 JUnit/MockMvc security & RBAC tests
│   ├── mvnw / mvnw.cmd
│   └── pom.xml
├── frontend-angular/                  # Angular 19 Dashboard (:4200)
│   └── src/app/
│       ├── models/copilot.models.ts
│       ├── services/api.service.ts
│       └── app.component.*            # Login, KPIs, Copilot chat, SVG charts & Security Trace
├── schema.sql                         # Control DB, 2 tenant ERP DBs & read-only MySQL users
├── seed_data.sql                      # 2 tenants, 8 role users, 15 months of ERP records
├── test_scenarios.md                  # Security & functional scenario matrix
├── candidate_instructions.md          # Quick-start, demo credentials & walkthrough script
├── setup_db.ps1                       # Loads MySQL schema/seed & verifies DB-level isolation
├── setup_local.ps1                    # Installs local Python & Angular dependencies + DB init
├── start_local.ps1                    # Launches FastAPI, Spring Boot & Angular locally
└── .env.example                       # Environment template
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Angular 19 (Standalone Components, TypeScript, SVG Charts) |
| Core API Gateway | Java 21/23 + Spring Boot 3.4.3 (`Spring Security`, `jjwt`, `JdbcTemplate`) |
| AI & Analytics Service | Python 3.13 + FastAPI + LangGraph + Pandas + NumPy |
| LLM Providers | Azure OpenAI + Local Ollama (`llama3.1:latest`) + Deterministic Fallback |
| SQL Safety | `sqlglot` (MySQL AST parsing & rewriting) |
| Database | MySQL 8.0 (Control DB + separate DB per tenant) |
| Testing | `pytest` (`36` tests) + `JUnit 5` / `MockMvc` (`7` tests) + Angular `ng build` |

---

## Security & Governance Architecture Note

### 1. Identity & Tenant Propagation
- Users log in via `POST /api/auth/login` against `shivaizer_control.users` (BCrypt hashes) and receive an HS256 JWT carrying `userId`, `username`, `tenantId`, `dbName`, and `role`.
- `JwtAuthFilter` resolves `TenantContext` strictly from the verified JWT—never from request payloads or client headers—and clears the `ThreadLocal` in a `finally` block.
- Any request carrying a forged `X-Tenant-Id` or `X-Role` header is immediately rejected with `403 Forbidden` and written to `audit_logs`.
- Spring Boot propagates verified claims to FastAPI over an HMAC-SHA256 signed `X-Service-Auth` header (`INTERNAL_SERVICE_SECRET`, 300-second replay window); unauthenticated or tampered calls to FastAPI fail with `401 Unauthorized`.

### 2. Backend-Enforced RBAC Matrix

| Role | Permitted Tables / Modules | Blocked Modules | Masked Columns |
| :--- | :--- | :--- | :--- |
| `ADMIN` | Sales, Purchases, Vendors, Inventory, BOMs, Audit Logs (own tenant) | Cross-tenant records | None |
| `SALES` | `sales_orders`, `sales_order_items`, `customers`, `items`, `inventory` | `purchase_orders`, `vendors`, `boms`, `audit_logs` | `unit_cost`, `quoted_unit_price` |
| `PURCHASE` | `purchase_orders`, `purchase_order_items`, `vendors`, `vendor_items`, `boms`, `bom_items`, `items`, `inventory` | `sales_orders`, `customers`, `audit_logs` | `selling_price`, `credit_limit` |
| `VIEWER` | Non-financial summary of `items` and `inventory` | Sales, Purchases, Vendors, BOMs, Stockout Forecasts, Audit Logs | `unit_cost`, `selling_price`, `quoted_unit_price`, `gstin`, `credit_limit` |

### 3. Query Validation, SQL Safety & Prompt-Injection Safeguards
- **Role-Scoped Schema RAG:** `retrieve_role_scoped_schema` strips unauthorized tables and blocked columns before building LLM context.
- **PromptGuard:** Blocks instruction overrides, secret extraction, privilege escalation, inline SQL payloads, and cross-tenant identifiers (`tenant_beta`, `Horizon Electro`, `Sentinel_Beta`, etc.).
- **SQL AST Validator (`sqlglot`):** Enforces a single `SELECT` statement, blocks `UNION`/`INTERSECT`/`EXCEPT`, blocks `INTO OUTFILE`/`SLEEP`/`BENCHMARK`/`LOAD_FILE`, blocks system schemas (`information_schema`, `mysql`, `performance_schema`, `sys`, `shivaizer_control`) and foreign tenant schemas, blocks `SELECT *` when columns are masked, and caps `LIMIT <= 200`.
- **Physical MySQL Isolation:** FastAPI connects via `copilot_alpha` (`GRANT SELECT ON shivaizer_tenant_alpha.*`) or `copilot_beta` (`GRANT SELECT ON shivaizer_tenant_beta.*`), so cross-database reads and write statements are impossible even at the MySQL engine level.

### 4. Deployment Assumptions
- Designed to align directly with Shivaizer's Angular frontend, Java Spring Boot backend, and separate MySQL database per client.
- In production, deploy FastAPI on a private subnet/container network reachable only by Spring Boot (optionally with mTLS alongside HMAC), store secrets in a vault (Azure Key Vault / AWS Secrets Manager), and load active tenant connection strings dynamically from `shivaizer_control.tenants`.

---

## Getting Started

### 1. Prerequisites
- MySQL Server 8.0 running locally (`127.0.0.1:3306`)
- Python 3.11+ (`3.13` verified), Java 21+ (`23` verified), Node.js 20+ (`22` verified)

### 2. Configure environment

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set `MYSQL_ADMIN_PASSWORD`, plus your preferred LLM mode (`LLM_MODE=auto | azure | ollama | deterministic`):

```env
# Azure OpenAI (optional)
AZURE_OPENAI_API_KEY=""
AZURE_OPENAI_ENDPOINT="https://your-resource-name.openai.azure.com/"
AZURE_OPENAI_DEPLOYMENT="gpt-4o-mini"

# Local Ollama (optional)
OLLAMA_BASE_URL="http://127.0.0.1:11434/v1"
OLLAMA_MODEL="llama3.1:latest"
```

### 3. Initialize databases & dependencies

```powershell
.\setup_local.ps1
```

> Loads `schema.sql` and `seed_data.sql` into MySQL 8.0, verifies `copilot_alpha` cross-DB isolation, creates `ai-service/.venv`, and installs Angular packages.

### 4. Launch the app

Run [start_local.ps1](./start_local.ps1) to open all 3 services in separate terminals automatically:

```powershell
.\start_local.ps1
```

> Or start each service manually in 3 terminals:
> ```powershell
> # Terminal 1 — FastAPI AI Service (:8000)
> cd ai-service; .\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
>
> # Terminal 2 — Spring Boot Gateway (:8080)
> cd backend-spring; .\mvnw.cmd spring-boot:run
>
> # Terminal 3 — Angular Dashboard (:4200)
> cd frontend-angular; npm start
> ```

Open **http://localhost:4200** in your browser. See [candidate_instructions.md](./candidate_instructions.md) for demo credentials and sample queries.

### 5. Run automated tests

```powershell
# Python AI, Security & Live MySQL Suite (36 tests)
cd ai-service
$env:RUN_MYSQL_TESTS = "1"
.\.venv\Scripts\pytest.exe -v

# Java Spring Boot Gateway Security & RBAC Suite (7 tests)
cd ..\backend-spring
.\mvnw.cmd test

# Angular Production Build
cd ..\frontend-angular
npm run build
```

---

## Deliverables Index

| File | Purpose |
| :--- | :--- |
| [schema.sql](./schema.sql) | Multi-tenant MySQL 8.0 DDL and least-privilege user grants |
| [seed_data.sql](./seed_data.sql) | Seed data across 2 tenants, 8 role users, and 15 months of ERP history |
| [test_scenarios.md](./test_scenarios.md) | Expected outcomes and verification mapping for all security and AI scenarios |
| [candidate_instructions.md](./candidate_instructions.md) | Reviewer quick-start, credentials, and live demo walkthrough |
| [setup_db.ps1](./setup_db.ps1) | Loads MySQL schema & seed data and verifies `copilot_alpha` isolation |
| [setup_local.ps1](./setup_local.ps1) | One-shot local environment setup (DB, Python `.venv`, Angular `npm`) |
| [start_local.ps1](./start_local.ps1) | Launches FastAPI (`:8000`), Spring Boot (`:8080`) & Angular (`:4200`) |
| [.env.example](./.env.example) | Environment configuration template |

---

*Built for secure, multi-tenant Enterprise ERP Intelligence.*
