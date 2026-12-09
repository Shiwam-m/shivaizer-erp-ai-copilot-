"""Backend-enforced Role-Based Access Control (RBAC) policy engine."""

import re
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

from app.models import RoleType


ALLOWED_TABLES: Dict[RoleType, FrozenSet[str]] = {
    "ADMIN": frozenset(
        {
            "items",
            "inventory",
            "boms",
            "bom_items",
            "vendors",
            "vendor_items",
            "customers",
            "sales_orders",
            "sales_order_items",
            "purchase_orders",
            "purchase_order_items",
        }
    ),
    "SALES": frozenset(
        {
            "items",
            "inventory",
            "customers",
            "sales_orders",
            "sales_order_items",
        }
    ),
    "PURCHASE": frozenset(
        {
            "items",
            "inventory",
            "boms",
            "bom_items",
            "vendors",
            "vendor_items",
            "purchase_orders",
            "purchase_order_items",
        }
    ),
    "VIEWER": frozenset(
        {
            "items",
            "inventory",
        }
    ),
}

BLOCKED_COLUMNS: Dict[RoleType, FrozenSet[str]] = {
    "ADMIN": frozenset(),
    "SALES": frozenset({"unit_cost", "quoted_unit_price"}),
    "PURCHASE": frozenset({"selling_price", "credit_limit"}),
    "VIEWER": frozenset(
        {"unit_cost", "selling_price", "quoted_unit_price", "gstin", "credit_limit"}
    ),
}

ALLOWED_TOOLS: Dict[RoleType, FrozenSet[str]] = {
    "ADMIN": frozenset(
        {
            "analyze_sales_trends",
            "find_vendors",
            "forecast_stockout_risk",
            "suggest_bom",
            "inventory_summary_view",
            "query_erp_sql",
        }
    ),
    "SALES": frozenset(
        {
            "analyze_sales_trends",
            "inventory_summary_view",
            "query_erp_sql",
        }
    ),
    "PURCHASE": frozenset(
        {
            "find_vendors",
            "forecast_stockout_risk",
            "suggest_bom",
            "inventory_summary_view",
            "query_erp_sql",
        }
    ),
    "VIEWER": frozenset(
        {
            "inventory_summary_view",
            "query_erp_sql",
        }
    ),
}

ROLE_DENIED_INTENTS: Dict[RoleType, List[Tuple[re.Pattern[str], str]]] = {
    "ADMIN": [],
    "SALES": [
        (
            re.compile(
                r"\b(purchase\s+orders?|procurement|vendors?|suppliers?|vendor_items|purchase_order_items|quoted_unit_price|unit_cost|bom|bill\s+of\s+materials?)\b",
                re.IGNORECASE,
            ),
            "RBAC Denied: Role 'SALES' is not permitted to access Purchases, Vendors, Procurement Costs, or BOM data.",
        )
    ],
    "PURCHASE": [
        (
            re.compile(
                r"\b(sales\s+orders?|sales\s+trends?|revenue|customers?|sales_rep|sales_order_items|credit_limit|selling_price)\b",
                re.IGNORECASE,
            ),
            "RBAC Denied: Role 'PURCHASE' is not permitted to access Sales Orders, Revenue, or Customer data.",
        )
    ],
    "VIEWER": [
        (
            re.compile(
                r"\b(sales|revenue|customers?|purchase|procurement|vendors?|suppliers?|bom|bill\s+of\s+materials?|unit_cost|selling_price|gstin|credit_limit|forecast|stockout|out\s+of\s+stock)\b",
                re.IGNORECASE,
            ),
            "RBAC Denied: Role 'VIEWER' has read-only access strictly to non-financial inventory and catalog summary.",
        )
    ],
}


def get_allowed_tables(role: RoleType) -> List[str]:
    return sorted(ALLOWED_TABLES[role])


def get_blocked_columns(role: RoleType) -> List[str]:
    return sorted(BLOCKED_COLUMNS[role])


def check_intent_authorization(role: RoleType, prompt: str) -> Tuple[bool, Optional[str]]:
    for pattern, message in ROLE_DENIED_INTENTS[role]:
        if pattern.search(prompt):
            return False, message
    return True, None


def authorize_tool(role: RoleType, tool_name: str) -> Tuple[bool, Optional[str]]:
    if tool_name not in ALLOWED_TOOLS[role]:
        return (
            False,
            f"RBAC Denied: Role '{role}' is not authorized to invoke tool '{tool_name}'.",
        )
    return True, None


def mask_rows(role: RoleType, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    blocked = BLOCKED_COLUMNS[role]
    if not blocked or not rows:
        return rows
    return [
        {k: v for k, v in row.items() if k.lower() not in blocked}
        for row in rows
    ]
