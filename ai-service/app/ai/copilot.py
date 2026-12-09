"""LangGraph + Azure OpenAI & Local Ollama Tool-Calling Copilot with safe fallback."""

import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple, TypedDict

from langgraph.graph import END, StateGraph
from openai import AzureOpenAI, OpenAI, OpenAIError

from app.ai.analytics import (
    ToolResult,
    analyze_sales_trends,
    find_vendors,
    forecast_stockout_risk,
    inventory_summary_view,
    run_validated_sql,
    suggest_bom,
)
from app.ai.schema_rag import retrieve_role_scoped_schema
from app.config import get_settings
from app.db_router import TenantDatabaseRouter, db_router
from app.models import CopilotQueryResponse, SecurityTrace, VerifiedUserContext
from app.security.prompt_guard import inspect_prompt
from app.security.rbac import (
    ALLOWED_TOOLS,
    check_intent_authorization,
    get_allowed_tables,
    get_blocked_columns,
)
from app.security.sql_guard import SqlValidationError


class CopilotState(TypedDict, total=False):
    user: VerifiedUserContext
    prompt: str
    db_name: str
    db_user: str
    schema_context: str
    blocked: bool
    block_reason: Optional[str]
    llm_mode_used: str
    tool_result: Optional[ToolResult]
    final_answer: str


def _tool_schemas_for_role(role: str) -> List[Dict[str, Any]]:
    allowed = ALLOWED_TOOLS[role]
    catalog: Dict[str, Dict[str, Any]] = {
        "analyze_sales_trends": {
            "type": "function",
            "function": {
                "name": "analyze_sales_trends",
                "description": "Analyze monthly sales revenue trends, MoM growth, and z-score anomalies for the last N months.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "months": {"type": "integer", "default": 12, "description": "Lookback months (3-24)."}
                    },
                },
            },
        },
        "find_vendors": {
            "type": "function",
            "function": {
                "name": "find_vendors",
                "description": "Find approved vendors and quotes filtered by item name/SKU and city or region (e.g. Delhi NCR).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "item_query": {"type": "string", "description": "Item name or SKU keywords."},
                        "location_query": {"type": "string", "description": "City or region such as Delhi NCR, Noida, Mumbai."},
                    },
                },
            },
        },
        "forecast_stockout_risk": {
            "type": "function",
            "function": {
                "name": "forecast_stockout_risk",
                "description": "Predict which inventory items are likely to go out of stock using daily burn rate and supplier lead time.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        "suggest_bom": {
            "type": "function",
            "function": {
                "name": "suggest_bom",
                "description": "Suggest a Bill of Materials (BOM) for a finished product with stock availability and vendor sourcing.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "product_query": {"type": "string", "description": "Finished product name or SKU."},
                        "batch_size": {"type": "integer", "default": 10},
                    },
                },
            },
        },
        "inventory_summary_view": {
            "type": "function",
            "function": {
                "name": "inventory_summary_view",
                "description": "View non-financial inventory stock levels and reorder thresholds.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        "query_erp_sql": {
            "type": "function",
            "function": {
                "name": "query_erp_sql",
                "description": "Execute a safe read-only MySQL SELECT query over permitted tables only (never SELECT * when columns are restricted).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sql": {"type": "string", "description": "Single MySQL SELECT query."}
                    },
                    "required": ["sql"],
                },
            },
        },
    }
    return [spec for name, spec in catalog.items() if name in allowed]


def _execute_tool(
    name: str,
    args: Dict[str, Any],
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: str,
) -> ToolResult:
    if name == "analyze_sales_trends":
        return analyze_sales_trends(db, tenant_id, role, months=int(args.get("months", 12)))
    if name == "find_vendors":
        return find_vendors(
            db,
            tenant_id,
            role,
            item_query=str(args.get("item_query", "")),
            location_query=str(args.get("location_query", "")),
        )
    if name == "forecast_stockout_risk":
        return forecast_stockout_risk(db, tenant_id, role)
    if name == "suggest_bom":
        return suggest_bom(
            db,
            tenant_id,
            role,
            product_query=str(args.get("product_query", "")),
            batch_size=int(args.get("batch_size", 10)),
        )
    if name == "inventory_summary_view":
        return inventory_summary_view(db, tenant_id, role)
    if name == "query_erp_sql":
        return run_validated_sql(db, tenant_id, role, sql=str(args.get("sql", "")))
    raise PermissionError(f"Unknown or unauthorized tool '{name}'.")


def _deterministic_route(
    prompt: str,
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: str,
) -> ToolResult:
    lower = prompt.lower()

    if any(k in lower for k in ("sales trend", "revenue trend", "last 12 months", "monthly sales", "anomal")):
        return analyze_sales_trends(db, tenant_id, role, months=12)

    if any(k in lower for k in ("out of stock", "stockout", "reorder", "low stock", "run out", "likely to go")):
        return forecast_stockout_risk(db, tenant_id, role)

    if any(k in lower for k in ("bom", "bill of material", "components for", "build ")):
        return suggest_bom(db, tenant_id, role, product_query=prompt)

    if any(k in lower for k in ("vendor", "supplier", "delhi", "ncr", "noida", "gurugram", "mumbai", "bengaluru")):
        loc = ""
        for candidate in ("Delhi NCR", "Noida", "Gurugram", "New Delhi", "Faridabad", "Mumbai", "Bengaluru", "Pune"):
            if candidate.lower() in lower:
                loc = candidate
                break
        item_q = re.sub(r"\b(find|show|list|vendors?|suppliers?|for|in|near|from)\b", " ", prompt, flags=re.IGNORECASE).strip()
        if loc:
            item_q = re.sub(re.escape(loc), " ", item_q, flags=re.IGNORECASE).strip()
        return find_vendors(db, tenant_id, role, item_query=item_q, location_query=loc)

    if any(k in lower for k in ("purchase order", "procurement", "po ")):
        sql = """
            SELECT po.po_number, v.vendor_name, v.city, po.order_date, po.expected_date, po.status, po.total_amount
            FROM purchase_orders po
            JOIN vendors v ON po.vendor_id = v.vendor_id
            ORDER BY po.order_date DESC
            LIMIT 25
        """
        return run_validated_sql(db, tenant_id, role, sql)

    if any(k in lower for k in ("customer", "sales order", "top sales", "orders")):
        sql = """
            SELECT so.so_number, c.customer_name, c.city, so.order_date, so.status, so.total_amount
            FROM sales_orders so
            JOIN customers c ON so.customer_id = c.customer_id
            ORDER BY so.order_date DESC
            LIMIT 25
        """
        return run_validated_sql(db, tenant_id, role, sql)

    return inventory_summary_view(db, tenant_id, role)


def _invoke_openai_compatible(
    client: OpenAI,
    model_name: str,
    user: VerifiedUserContext,
    prompt: str,
    schema_context: str,
    db: TenantDatabaseRouter,
) -> Tuple[ToolResult, str]:
    """Run tool-calling + grounded synthesis against Azure OpenAI or local Ollama."""
    system_msg = (
        f"You are Shivaizer ERP AI Copilot for tenant '{user.tenant_id}' and role '{user.role}'. "
        "Never invent numbers or query unauthorized tables. Use the provided tools to retrieve live ERP data.\n\n"
        + schema_context
    )
    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": prompt},
    ]
    tools = _tool_schemas_for_role(user.role)
    resp = client.chat.completions.create(
        model=model_name,
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=0.1,
        max_tokens=220,
    )
    choice = resp.choices[0].message
    tool_calls = list(choice.tool_calls or [])

    if tool_calls:
        primary_result: Optional[ToolResult] = None
        clean_tool_calls = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments or "{}",
                },
            }
            for tc in tool_calls
        ]
        messages.append(
            {
                "role": "assistant",
                "content": choice.content or "",
                "tool_calls": clean_tool_calls,
            }
        )
        for tc in tool_calls:
            fn_name = tc.function.name
            fn_args = json.loads(tc.function.arguments or "{}")
            res = _execute_tool(fn_name, fn_args, db, user.tenant_id, user.role)
            if primary_result is None:
                primary_result = res
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(
                        {"summary": res.summary, "rows": res.table_rows[:6]}
                    ),
                }
            )

        assert primary_result is not None
        follow_up = client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=0.2,
            max_tokens=220,
        )
        answer = (follow_up.choices[0].message.content or "").strip() or primary_result.summary
        return primary_result, answer

    # Model did not emit a tool call: fetch grounded data via guarded router, then ask LLM to summarize it.
    tool_result = _deterministic_route(prompt, db, user.tenant_id, user.role)
    grounded_prompt = (
        f"User question: {prompt}\n"
        f"Verified ERP Summary: {tool_result.summary}\n"
        f"Sample Grounded Rows (JSON): {json.dumps(tool_result.table_rows[:6])}\n"
        "Write a concise, accurate business answer strictly from these verified ERP facts."
    )
    synth = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "You summarize verified ERP query results concisely without inventing data."},
            {"role": "user", "content": grounded_prompt},
        ],
        temperature=0.2,
        max_tokens=220,
    )
    answer = (synth.choices[0].message.content or "").strip() or tool_result.summary
    return tool_result, answer


def build_copilot_graph(db: TenantDatabaseRouter = db_router):
    logger = logging.getLogger(__name__)

    def guard_node(state: CopilotState) -> CopilotState:
        user = state["user"]
        prompt = state["prompt"]

        safe_prompt, prompt_reason = inspect_prompt(prompt, user.tenant_id)
        if not safe_prompt:
            return {**state, "blocked": True, "block_reason": prompt_reason, "final_answer": prompt_reason or "Blocked."}

        rbac_ok, rbac_reason = check_intent_authorization(user.role, prompt)
        if not rbac_ok:
            return {**state, "blocked": True, "block_reason": rbac_reason, "final_answer": rbac_reason or "RBAC Denied."}

        return {**state, "blocked": False, "block_reason": None}

    def rag_node(state: CopilotState) -> CopilotState:
        if state.get("blocked"):
            return state
        schema_ctx = retrieve_role_scoped_schema(state["user"].role, state["prompt"])
        return {**state, "schema_context": schema_ctx}

    def agent_node(state: CopilotState) -> CopilotState:
        if state.get("blocked"):
            return state

        settings = get_settings()
        user = state["user"]
        prompt = state["prompt"]
        schema_ctx = state.get("schema_context", "")
        mode = settings.llm_mode.strip().lower()
        active_provider = "deterministic-fallback"

        try:
            # 1. Try Azure OpenAI when mode is 'azure' or 'auto' (and configured)
            if mode in {"auto", "azure"} and settings.azure_is_configured():
                active_provider = f"azure-openai:{settings.azure_openai_deployment}"
                try:
                    azure_client = AzureOpenAI(
                        api_key=settings.azure_openai_api_key.strip(),
                        azure_endpoint=settings.normalized_azure_endpoint(),
                        api_version=settings.azure_openai_api_version,
                        timeout=20.0,
                        max_retries=0,
                    )
                    tool_result, answer = _invoke_openai_compatible(
                        azure_client, settings.azure_openai_deployment, user, prompt, schema_ctx, db
                    )
                    return {
                        **state,
                        "llm_mode_used": active_provider,
                        "tool_result": tool_result,
                        "final_answer": answer,
                    }
                except (PermissionError, SqlValidationError):
                    raise
                except (OpenAIError, Exception) as az_err:
                    logger.warning("Azure OpenAI failed (%s); checking fallback.", az_err)
                    if mode == "azure":
                        return {
                            **state,
                            "blocked": True,
                            "block_reason": f"Azure OpenAI error: {az_err}",
                            "llm_mode_used": active_provider,
                            "final_answer": f"Azure OpenAI request failed: {az_err}",
                        }

            # 2. Try Local Ollama (e.g., llama3.1:latest) when mode is 'ollama' or 'auto'
            if mode in {"auto", "ollama"} and settings.ollama_is_configured():
                active_provider = f"ollama:{settings.ollama_model}"
                try:
                    ollama_client = OpenAI(
                        base_url=settings.ollama_base_url.strip(),
                        api_key="ollama",
                        timeout=30.0,
                        max_retries=0,
                    )
                    tool_result, answer = _invoke_openai_compatible(
                        ollama_client, settings.ollama_model, user, prompt, schema_ctx, db
                    )
                    return {
                        **state,
                        "llm_mode_used": active_provider,
                        "tool_result": tool_result,
                        "final_answer": answer,
                    }
                except (PermissionError, SqlValidationError):
                    raise
                except (OpenAIError, Exception) as ol_err:
                    logger.warning("Ollama failed (%s); falling back to deterministic router.", ol_err)
                    if mode == "ollama":
                        return {
                            **state,
                            "blocked": True,
                            "block_reason": f"Ollama error: {ol_err}",
                            "llm_mode_used": active_provider,
                            "final_answer": f"Local Ollama request failed: {ol_err}",
                        }

            # 3. Deterministic guarded tool-routing fallback
            tool_result = _deterministic_route(prompt, db, user.tenant_id, user.role)
            return {
                **state,
                "llm_mode_used": "deterministic-fallback",
                "tool_result": tool_result,
                "final_answer": tool_result.summary,
            }
        except (PermissionError, SqlValidationError) as sec_err:
            return {
                **state,
                "blocked": True,
                "block_reason": str(sec_err),
                "llm_mode_used": active_provider,
                "final_answer": str(sec_err),
            }

    graph = StateGraph(CopilotState)
    graph.add_node("guard", guard_node)
    graph.add_node("rag", rag_node)
    graph.add_node("agent", agent_node)
    graph.set_entry_point("guard")
    graph.add_edge("guard", "rag")
    graph.add_edge("rag", "agent")
    graph.add_edge("agent", END)
    return graph.compile()


copilot_graph = build_copilot_graph()


def run_copilot_query(
    user: VerifiedUserContext,
    prompt: str,
    router: TenantDatabaseRouter = db_router,
) -> CopilotQueryResponse:
    t0 = time.perf_counter()
    db_name, db_user, _ = router.get_tenant_db_info(user.tenant_id)

    graph = copilot_graph if router is db_router else build_copilot_graph(router)
    result_state: CopilotState = graph.invoke(
        {
            "user": user,
            "prompt": prompt,
            "db_name": db_name,
            "db_user": db_user,
            "llm_mode_used": "guard",
        }
    )
    latency_ms = int((time.perf_counter() - t0) * 1000)

    blocked = bool(result_state.get("blocked"))
    tool_res = result_state.get("tool_result")
    trace = SecurityTrace(
        tenant_id=user.tenant_id,
        db_name=db_name,
        db_user=db_user,
        role=user.role,
        llm_mode_used=result_state.get("llm_mode_used", "guard"),
        prompt_guard_passed=not (blocked and "injection" in (result_state.get("block_reason") or "").lower() or "cross-tenant" in (result_state.get("block_reason") or "").lower()),
        rbac_decision="BLOCKED" if blocked else "ALLOWED",
        allowed_tables=get_allowed_tables(user.role),
        masked_columns=get_blocked_columns(user.role),
        tool_used=tool_res.tool_used if tool_res else None,
        validated_sql=tool_res.validated_sql if tool_res else None,
        block_reason=result_state.get("block_reason"),
        latency_ms=latency_ms,
    )

    return CopilotQueryResponse(
        request_id=user.request_id,
        status="blocked" if blocked else "ok",
        answer=result_state.get("final_answer", ""),
        kpis=tool_res.kpis if tool_res and not blocked else [],
        chart=tool_res.chart if tool_res and not blocked else None,
        table_columns=tool_res.table_columns if tool_res and not blocked else [],
        table_rows=tool_res.table_rows if tool_res and not blocked else [],
        security_trace=trace,
    )
