"""Role-scoped Schema & ERP Business Glossary RAG retriever."""

from dataclasses import dataclass
from typing import List, Set

from app.models import RoleType
from app.security.rbac import ALLOWED_TABLES, BLOCKED_COLUMNS


@dataclass(frozen=True)
class SchemaDoc:
    table: str
    description: str
    columns: List[str]
    keywords: Set[str]


SCHEMA_DOCS: List[SchemaDoc] = [
    SchemaDoc(
        table="items",
        description="Master catalog of finished goods, components, and raw materials with reorder levels and lead times.",
        columns=[
            "item_id",
            "sku",
            "item_name",
            "category",
            "item_type",
            "uom",
            "unit_cost",
            "selling_price",
            "reorder_level",
            "safety_stock",
            "lead_time_days",
        ],
        keywords={"item", "sku", "product", "catalog", "reorder", "lead time", "stock"},
    ),
    SchemaDoc(
        table="inventory",
        description="Current warehouse inventory showing quantity_on_hand and reserved_qty per item.",
        columns=[
            "inventory_id",
            "item_id",
            "warehouse_code",
            "warehouse_city",
            "quantity_on_hand",
            "reserved_qty",
            "last_restocked_at",
        ],
        keywords={"inventory", "stock", "warehouse", "out of stock", "quantity"},
    ),
    SchemaDoc(
        table="boms",
        description="Bill of Materials headers linking finished_item_id to assembly versions.",
        columns=["bom_id", "finished_item_id", "bom_code", "version", "notes"],
        keywords={"bom", "bill of material", "assembly", "product", "manufacture"},
    ),
    SchemaDoc(
        table="bom_items",
        description="Component breakdown for each BOM including qty_per_unit and scrap_factor_pct.",
        columns=["bom_item_id", "bom_id", "component_item_id", "qty_per_unit", "scrap_factor_pct"],
        keywords={"bom", "component", "material", "scrap", "quantity"},
    ),
    SchemaDoc(
        table="vendors",
        description="Approved suppliers with city, region (e.g. Delhi NCR, West India), rating, and payment_terms.",
        columns=["vendor_id", "vendor_code", "vendor_name", "city", "region", "state", "rating", "payment_terms", "gstin"],
        keywords={"vendor", "supplier", "delhi", "ncr", "noida", "gurugram", "rating"},
    ),
    SchemaDoc(
        table="vendor_items",
        description="Supplier item quotes mapping vendor_id and item_id with quoted_unit_price, min_order_qty, lead_time_days, is_preferred.",
        columns=["vendor_item_id", "vendor_id", "item_id", "quoted_unit_price", "min_order_qty", "lead_time_days", "is_preferred"],
        keywords={"vendor", "price", "quote", "moq", "preferred", "lead time"},
    ),
    SchemaDoc(
        table="customers",
        description="B2B customers with segment, city, region, gstin, and credit_limit.",
        columns=["customer_id", "customer_code", "customer_name", "segment", "city", "region", "gstin", "credit_limit"],
        keywords={"customer", "client", "buyer", "segment", "credit"},
    ),
    SchemaDoc(
        table="sales_orders",
        description="Customer sales orders with order_date, status, total_amount, and sales_rep.",
        columns=["so_id", "so_number", "customer_id", "order_date", "status", "total_amount", "sales_rep"],
        keywords={"sales", "revenue", "trend", "month", "order", "top"},
    ),
    SchemaDoc(
        table="sales_order_items",
        description="Line items per sales order with item_id, quantity, unit_price, and line_total.",
        columns=["so_item_id", "so_id", "item_id", "quantity", "unit_price", "line_total"],
        keywords={"sales", "quantity", "demand", "item", "units"},
    ),
    SchemaDoc(
        table="purchase_orders",
        description="Supplier purchase orders with order_date, expected_date, status, total_amount, buyer_name.",
        columns=["po_id", "po_number", "vendor_id", "order_date", "expected_date", "status", "total_amount", "buyer_name"],
        keywords={"purchase", "po", "procurement", "spend", "buyer"},
    ),
    SchemaDoc(
        table="purchase_order_items",
        description="Line items per purchase order with item_id, quantity, unit_cost, and line_total.",
        columns=["po_item_id", "po_id", "item_id", "quantity", "unit_cost", "line_total"],
        keywords={"purchase", "cost", "quantity", "po"},
    ),
]

BUSINESS_GLOSSARY = (
    "ERP Business Rules:\n"
    "- 'Delhi NCR' includes region='Delhi NCR' or city IN ('New Delhi', 'Noida', 'Gurugram', 'Faridabad', 'Ghaziabad').\n"
    "- Available stock = (quantity_on_hand - reserved_qty).\n"
    "- Stockout risk = days_of_cover <= lead_time_days * 1.5 or available_stock <= reorder_level.\n"
    "- Sales trend anomalies are flagged when monthly revenue deviates by |z-score| >= 1.5 from the 12-month mean."
)


def retrieve_role_scoped_schema(role: RoleType, query: str) -> str:
    """Retrieve ONLY schema docs permitted for the caller's role (prevents schema leakage)."""
    allowed = ALLOWED_TABLES[role]
    blocked_cols = BLOCKED_COLUMNS[role]
    tokens = set(query.lower().split())

    permitted_docs = [doc for doc in SCHEMA_DOCS if doc.table in allowed]

    def score(doc: SchemaDoc) -> int:
        overlap = len(doc.keywords & tokens)
        return overlap + (2 if any(k in query.lower() for k in doc.keywords) else 0)

    ranked = sorted(permitted_docs, key=score, reverse=True)
    lines: List[str] = [f"Role '{role}' Permitted MySQL Tables:"]
    for doc in ranked[:6]:
        visible_cols = [c for c in doc.columns if c.lower() not in blocked_cols]
        lines.append(f"- {doc.table} ({', '.join(visible_cols)}): {doc.description}")
    lines.append(BUSINESS_GLOSSARY)
    return "\n".join(lines)
