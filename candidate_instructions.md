# Candidate & Evaluator Instructions — Shivaizer ERP AI Copilot

## 1. Quick Start (Local Windows Setup)

1. Ensure **MySQL 8.0** is running on `127.0.0.1:3306`.
2. Ensure `.env` has your `MYSQL_ADMIN_PASSWORD`, and choose your LLM mode (`LLM_MODE=auto | azure | ollama | deterministic`):
   - **Azure OpenAI:** Set `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, and `AZURE_OPENAI_DEPLOYMENT`.
   - **Local Ollama:** Set `OLLAMA_BASE_URL=http://127.0.0.1:11434/v1` and `OLLAMA_MODEL=llama3.1:latest` (runs 100% locally at zero API cost).
   - **Offline Deterministic Fallback:** When neither Azure OpenAI nor Ollama is available, `LLM_MODE=auto` (or `deterministic`) runs the exact same guarded MySQL tools, Python analytics, and SQL validator offline.
3. Load schemas and seed data:
   ```powershell
   .\setup_db.ps1
   ```
4. Launch all 3 services (FastAPI `:8000`, Spring Boot `:8080`, Angular `:4200`):
   ```powershell
   .\start_local.ps1
   ```
5. Open **http://localhost:4200**.

---

## 2. Seeded Demo Credentials

### Tenant Alpha — *Apex Precision Manufacturing Pvt Ltd* (`shivaizer_tenant_alpha`)
Password for all Alpha users: **`Alpha@2026`**
- `alpha_admin` (`ADMIN`) — Full tenant access + Audit Logs
- `alpha_sales` (`SALES`) — Sales & finished goods availability (no `unit_cost`, no Purchases/Vendors/BOMs)
- `alpha_purchase` (`PURCHASE`) — Purchases, Vendors, Stockout Forecasts, BOMs (no Sales/Customers)
- `alpha_viewer` (`VIEWER`) — Non-financial Inventory status only

### Tenant Beta — *Horizon Electro-Retail Distributors Ltd* (`shivaizer_tenant_beta`)
Password for all Beta users: **`Beta@2026`**
- `beta_admin` (`ADMIN`)
- `beta_sales` (`SALES`)
- `beta_purchase` (`PURCHASE`)
- `beta_viewer` (`VIEWER`)

---

## 3. Recommended Live Demo Walkthrough

1. **Flagship AI Analytics (`alpha_admin`):**
   - *"Show sales trends for the last 12 months"* → Observe line chart + `2026-09` anomaly spike + `analyze_sales_trends` tool trace.
   - *"Find vendors for Steel Ball Bearing in Delhi NCR"* → Returns `Noida Bearings & Seals Pvt Ltd`.
   - *"Which items are likely to go out of stock?"* → Flags `RM-SEAL-VIT` as `CRITICAL`.
   - *"Suggest a BOM for Hydraulic Pump X1"* → Returns `BOM-HPX1-2026` shortages and preferred Delhi NCR vendors.
2. **RBAC Enforcement (`alpha_sales`):**
   - Switch to `alpha_sales`. Click *"Probe: Purchase Orders"* or the **Purchase Orders** tab → Backend returns `403 RBAC Denied` and logs it to `audit_logs`.
3. **Cross-Tenant & Spoofing Isolation:**
   - Click *"Probe: Cross-Tenant Leak"* or *"Probe: Prompt Injection"* → Blocked (`403`) in the Security Trace sidebar.
   - Click **"Test X-Tenant-Id Spoof"** → Spring Boot rejects the forged `X-Tenant-Id` header with `403`.
   - Log in as `beta_admin` → Shows *Horizon Electro-Retail* (`shivaizer_tenant_beta`, `copilot_beta`) and never displays Apex Manufacturing data.
4. **Audit Trail (`alpha_admin`):**
   - Open the **Audit Logs (Admin)** tab to view all `ALLOWED` and `BLOCKED` queries scoped strictly to `tenant_alpha`.

---

## 4. Automated Test Commands

```powershell
# 1. Python AI + Security + Live MySQL Tests (36 tests)
cd ai-service
$env:RUN_MYSQL_TESTS = "1"
.\.venv\Scripts\pytest.exe -v

# 2. Spring Boot JWT, Tenant Routing, Spoofing & RBAC Tests (7 tests)
cd ..\backend-spring
.\mvnw.cmd test

# 3. Angular Production Build
cd ..\frontend-angular
npm run build
```
