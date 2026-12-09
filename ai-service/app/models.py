"""Pydantic request, response, and security trace contracts."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


RoleType = Literal["ADMIN", "SALES", "PURCHASE", "VIEWER"]


class VerifiedUserContext(BaseModel):
    user_id: int
    username: str
    tenant_id: str
    role: RoleType
    request_id: str


class CopilotQueryRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)


class ChartSeries(BaseModel):
    chart_type: Literal["bar", "line"] = "bar"
    title: str
    labels: List[str]
    values: List[float]
    unit: str = ""
    anomalies: List[str] = Field(default_factory=list)


class KpiCard(BaseModel):
    label: str
    value: str
    subtext: str = ""
    tone: Literal["neutral", "positive", "warning", "danger"] = "neutral"


class SecurityTrace(BaseModel):
    tenant_id: str
    db_name: str
    db_user: str
    role: RoleType
    llm_mode_used: str
    prompt_guard_passed: bool
    rbac_decision: Literal["ALLOWED", "BLOCKED"]
    allowed_tables: List[str] = Field(default_factory=list)
    masked_columns: List[str] = Field(default_factory=list)
    tool_used: Optional[str] = None
    validated_sql: Optional[str] = None
    block_reason: Optional[str] = None
    latency_ms: int = 0


class CopilotQueryResponse(BaseModel):
    request_id: str
    status: Literal["ok", "blocked"]
    answer: str
    kpis: List[KpiCard] = Field(default_factory=list)
    chart: Optional[ChartSeries] = None
    table_columns: List[str] = Field(default_factory=list)
    table_rows: List[Dict[str, Any]] = Field(default_factory=list)
    security_trace: SecurityTrace
