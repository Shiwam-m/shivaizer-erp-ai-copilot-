"""FastAPI application entrypoint for Shivaizer ERP AI Copilot Service."""

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse

from app.ai.copilot import run_copilot_query
from app.config import get_settings
from app.models import CopilotQueryRequest, CopilotQueryResponse, VerifiedUserContext
from app.security.internal_auth import verify_internal_context
from app.security.rbac import ALLOWED_TOOLS, get_allowed_tables, get_blocked_columns

app = FastAPI(
    title="Shivaizer ERP AI Copilot Service",
    version="1.0.0",
    description="Tenant-isolated, RBAC-enforced AI & analytics service for Shivaizer ERP.",
)


@app.get("/health")
def health_check():
    settings = get_settings()
    return {
        "status": "healthy",
        "service": "shivaizer-ai-copilot",
        "llm_mode": settings.llm_mode,
        "azure_openai_configured": settings.azure_is_configured(),
        "ollama_configured": settings.ollama_is_configured(),
        "ollama_model": settings.ollama_model,
    }


@app.get("/internal/v1/copilot/capabilities")
def get_capabilities(user: VerifiedUserContext = Depends(verify_internal_context)):
    sample_prompts = {
        "ADMIN": [
            "Show sales trends for the last 12 months",
            "Find vendors for Steel Ball Bearing in Delhi NCR",
            "Which items are likely to go out of stock?",
            "Suggest a BOM for Hydraulic Pump X1",
        ],
        "SALES": [
            "Show sales trends for the last 12 months",
            "List recent sales orders and customers",
            "Show current inventory stock levels",
        ],
        "PURCHASE": [
            "Find vendors for Steel Ball Bearing in Delhi NCR",
            "Which items are likely to go out of stock?",
            "Suggest a BOM for Hydraulic Pump X1",
            "List recent purchase orders",
        ],
        "VIEWER": [
            "Show current inventory stock levels",
        ],
    }
    return {
        "tenant_id": user.tenant_id,
        "role": user.role,
        "allowed_tables": get_allowed_tables(user.role),
        "blocked_columns": get_blocked_columns(user.role),
        "allowed_tools": sorted(ALLOWED_TOOLS[user.role]),
        "sample_prompts": sample_prompts.get(user.role, []),
    }


@app.post("/internal/v1/copilot/query", response_model=CopilotQueryResponse)
def query_copilot(
    req: CopilotQueryRequest,
    user: VerifiedUserContext = Depends(verify_internal_context),
):
    response = run_copilot_query(user=user, prompt=req.prompt)
    if response.status == "blocked":
        return JSONResponse(status_code=403, content=response.model_dump())
    return response
