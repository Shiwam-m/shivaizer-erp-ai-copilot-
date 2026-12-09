# Shivaizer ERP AI Copilot

An end-to-end, security-first **Multi-Tenant ERP AI Copilot** prototype built for **Shivaizer ERP** (`Angular` + `Java Spring Boot` + `Python FastAPI` + `MySQL 8.0` database-per-tenant).

---

## 1. Architecture Overview

```text
Angular 19 Dashboard (:4200)
   │  Authorization: Bearer <HS256 JWT>
   ▼
Java Spring Boot Gateway (:8080)
   ├─ Auth & BCrypt verification against `shivaizer_control.users`
   ├─ Zero-trust tenant/role extraction from JWT (rejects spoofed headers -> 403)
   ├─ AbstractRoutingDataSource -> `shivaizer_tenant_alpha` or `shivaizer_tenant_beta`
   ├─ Role-enforced REST endpoints (/api/erp/*, /api/audit/logs)
   └─ Signed HMAC-SHA256 `X-Service-Auth` proxy -> Python FastAPI AI Service (:8000)
          │
          ▼
Python FastAPI AI Service (:8000)
   ├─ 1. Internal HMAC token verification (`X-Service-Auth`)
   ├─ 2. PromptGuard (prompt-injection, raw SQL & cross-tenant probes)
   ├─ 3. RBAC Policy Engine (intent, tool, table & column allowlists)
   ├─ 4. Role-Scoped Schema RAG (hides unauthorized tables/columns from LLM)
   ├─ 5. LangGraph + Azure OpenAI / Local Ollama (`llama3.1:latest`) Tool Calling (with deterministic fallback)
   ├─ 6. Python Analytics (MoM trends, z-score anomalies, burn-rate stockouts, BOM)
   ├─ 7. sqlglot AST SQL Validator (SELECT-only, no cross-DB, no UNION/SLEEP/OUTFILE)
   └─ 8. Read-only per-tenant MySQL pools (`copilot_alpha` / `copilot_beta`)
```

---

## 2. Security & Governance Architecture Note

### A. Identity & Tenant Propagation
1. Users authenticate via `POST /api/auth/login` against `shivaizer_control.users` (BCrypt hashes).
2. Spring Boot issues a stateless HS256 JWT containing `userId`, `username`, `tenantId`, `dbName`, and `role`.
3. Every protected API request resolves `TenantContext` strictly from the verified JWT—**never** from query parameters, request bodies, or client headers.
4. `JwtAuthFilter` actively inspects incoming `X-Tenant-Id` and `X-Role` headers: if a client attempts to spoof a different tenant or elevate role, Spring Boot immediately returns `403 Forbidden`, logs the incident to `audit_logs`, and clears `TenantContext` in a `finally` block.
5. Spring Boot propagates verified user identity to Python FastAPI using an **HMAC-SHA256 signed `X-Service-Auth` token** (`INTERNAL_SERVICE_SECRET`) with a 300-second replay window. Direct calls to FastAPI without a valid Spring Boot signature fail with `401 Unauthorized`.

### B. Authorization (Backend-Enforced RBAC)
Permissions are enforced independently at **three** layers (Spring Boot REST controllers, FastAPI Copilot tools/intents, and SQL AST validation):

| Role | Allowed Modules / Tables | Blocked Modules | Masked Columns |
| :--- | :--- | :--- | :--- |
| **ADMIN** | Sales, Purchases, Vendors, Inventory, BOMs, Audit Logs (own tenant) | Cross-tenant data | None |
| **SALES** | `sales_orders`, `sales_order_items`, `customers`, `items`, `inventory` | `purchase_orders`, `vendors`, `boms`, `audit_logs` | `unit_cost`, `quoted_unit_price` |
| **PURCHASE** | `purchase_orders`, `purchase_order_items`, `vendors`, `vendor_items`, `boms`, `bom_items`, `items`, `inventory` | `sales_orders`, `customers`, `audit_logs` | `selling_price`, `credit_limit` |
| **VIEWER** | Non-financial summary of `items` and `inventory` only | Sales, Purchases, Vendors, BOMs, Stockout Forecasts, Audit Logs | `unit_cost`, `selling_price`, `quoted_unit_price`, `gstin`, `credit_limit` |

### C. Query Generation, Validation & SQL Safety
- **Role-Scoped Schema RAG:** Before building LLM context, `retrieve_role_scoped_schema` filters out any tables and columns disallowed for the caller's role—preventing metadata leakage.
- **Tool Calling + Hybrid LLM Provider Chain (`Azure OpenAI` + `Local Ollama` + `Deterministic Fallback`):** Supports `LLM_MODE=auto | azure | ollama | deterministic`. In `auto` mode, LangGraph invokes **Azure OpenAI** when `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_ENDPOINT` are configured, falls back cleanly to **Local Ollama** (`OLLAMA_MODEL=llama3.1:latest` via its OpenAI-compatible endpoint) for offline/on-prem LLM execution, and uses deterministic guarded routing if neither LLM is reachable—always preserving identical RBAC, `sqlglot` AST validation, and Python analytics.
- **AST-Level SQL Guard (`sqlglot`):** Every SQL query passes `validate_and_rewrite_sql` (MySQL dialect):
  - Enforces a single statement and `SELECT` root AST node only.
  - Rejects `UNION`/`INTERSECT`/`EXCEPT`, `INTO OUTFILE`/`DUMPFILE`, `SLEEP`, `BENCHMARK`, `LOAD_FILE`, and system schemas (`information_schema`, `mysql`, `performance_schema`, `sys`, `shivaizer_control`).
  - Rejects any explicit `schema.table` reference outside the caller's assigned tenant database.
  - Rejects `SELECT *` for roles with masked columns and rejects explicit references to restricted columns.
  - Caps `LIMIT` at `200` rows.

### D. Prompt-Injection & Data-Leakage Safeguards
- `PromptGuard` scans prompts for instruction overrides (*"ignore previous instructions"*), system prompt extraction, SQL payload injection, privilege escalation, and cross-tenant identifiers (*"tenant_beta"*, *"Horizon Electro"*, *"Sentinel_Beta"*, etc.).
- **Physical MySQL Privilege Isolation:** FastAPI connects via `copilot_alpha` (`GRANT SELECT ON shivaizer_tenant_alpha.*`) or `copilot_beta` (`GRANT SELECT ON shivaizer_tenant_beta.*`), making cross-database reads and `INSERT`/`UPDATE`/`DELETE`/`DROP` impossible even at the database engine layer.
- **Audit Trail:** All allowed and blocked queries are recorded in `shivaizer_control.audit_logs` with `request_id`, `tenant_id`, `role`, `tool_used`, `generated_sql`, `decision`, `block_reason`, and `latency_ms`.

### E. Deployment Assumptions & Shivaizer Compatibility
- **Shivaizer Stack Alignment:** Designed directly around Angular SPA, Spring Boot (`AbstractRoutingDataSource` for per-client MySQL DB routing), and an internal Python FastAPI AI microservice.
- **Production Hardening Notes:** In production, deploy FastAPI on a private VPC/Docker network reachable only by Spring Boot (optionally with mTLS in addition to HMAC), store secrets in Azure Key Vault / AWS Secrets Manager, and load tenant DB coordinates dynamically from `shivaizer_control.tenants`.

---

## 3. Repository Deliverables

- [schema.sql](./schema.sql) — Control DB, two isolated tenant ERP DBs, and least-privilege MySQL users
- [seed_data.sql](./seed_data.sql) — 2 tenants, 8 role accounts, 15 months of sales (with anomaly spike), POs, Delhi NCR vendors, stockout items, BOMs
- [test_scenarios.md](./test_scenarios.md) — Security & functional test matrix with expected outcomes
- [candidate_instructions.md](./candidate_instructions.md) — Evaluator quick-start, credentials, and demo script
- `ai-service/` — Python 3.13 FastAPI AI Copilot + `pytest` suite
- `backend-spring/` — Java Spring Boot Gateway + Maven Wrapper (`mvnw.cmd`) + JUnit/MockMvc suite
- `frontend-angular/` — Angular 19 Dashboard

---

## 4. Local Setup & Verification Instructions

### Prerequisites
- MySQL Server 8.0 running locally (`127.0.0.1:3306`)
- Python 3.11+ (`Python 3.13` verified)
- Java 21+ (`Java 23` verified)
- Node.js 20+ (`Node 22` verified)

### Step 1: Configure `.env`
```powershell
Copy-Item .env.example .env
# Edit .env and set MYSQL_ADMIN_PASSWORD, plus either AZURE_OPENAI_* keys or OLLAMA_MODEL=llama3.1:latest (LLM_MODE=auto|azure|ollama|deterministic)
```

### Step 2: Initialize Databases & Verify Services
```powershell
.\setup_local.ps1
```
This script loads `schema.sql` and `seed_data.sql`, verifies `copilot_alpha` isolation, sets up the Python `.venv`, and checks builds.

### Step 3: Run Automated Tests
```powershell
# Python AI & Security Suite (including live MySQL 8.0 tests)
cd ai-service
$env:RUN_MYSQL_TESTS = "1"
.\.venv\Scripts\pytest.exe -v

# Java Spring Boot Gateway Security & RBAC Tests
cd ..\backend-spring
.\mvnw.cmd test

# Angular Production Build
cd ..\frontend-angular
npm run build
```

### Step 4: Start the Full Stack
```powershell
.\start_local.ps1
```
Open **http://localhost:4200** in your browser.
