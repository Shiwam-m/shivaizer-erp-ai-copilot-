"""Hybrid SQL + Python statistical analytics tools for the ERP Copilot."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from app.db_router import TenantDatabaseRouter
from app.models import ChartSeries, KpiCard, RoleType
from app.security.rbac import authorize_tool, mask_rows
from app.security.sql_guard import SqlValidationError, validate_and_rewrite_sql


@dataclass
class ToolResult:
    tool_used: str
    validated_sql: str
    summary: str
    kpis: List[KpiCard]
    chart: Optional[ChartSeries]
    table_columns: List[str]
    table_rows: List[Dict[str, Any]]


def _json_safe(val: Any) -> Any:
    if isinstance(val, Decimal):
        return round(float(val), 2)
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    return val


def _normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{k: _json_safe(v) for k, v in row.items()} for row in rows]


def _guarded_query(
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: RoleType,
    raw_sql: str,
    params: Tuple[Any, ...] = (),
) -> Tuple[str, List[Dict[str, Any]]]:
    db_name, _, _ = db.get_tenant_db_info(tenant_id)
    validated_sql = validate_and_rewrite_sql(raw_sql, role=role, allowed_tenant_db=db_name)
    rows = db.execute_read_only(tenant_id, validated_sql, params)
    masked = mask_rows(role, _normalize_rows(rows))
    return validated_sql, masked


def analyze_sales_trends(
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: RoleType,
    months: int = 12,
) -> ToolResult:
    ok, err = authorize_tool(role, "analyze_sales_trends")
    if not ok:
        raise PermissionError(err)

    months = max(3, min(int(months), 24))
    raw_sql = f"""
        SELECT DATE_FORMAT(order_date, '%Y-%m') AS sales_month,
               COUNT(so_id) AS order_count,
               SUM(total_amount) AS monthly_revenue
        FROM sales_orders
        WHERE status <> 'CANCELLED'
          AND order_date >= DATE_SUB('2026-12-31', INTERVAL {months} MONTH)
        GROUP BY DATE_FORMAT(order_date, '%Y-%m')
        ORDER BY sales_month ASC
    """
    validated_sql, rows = _guarded_query(db, tenant_id, role, raw_sql)
    if not rows:
        return ToolResult(
            tool_used="analyze_sales_trends",
            validated_sql=validated_sql,
            summary="No sales order history was found for the requested period.",
            kpis=[],
            chart=None,
            table_columns=[],
            table_rows=[],
        )

    df = pd.DataFrame(rows)
    df["monthly_revenue"] = df["monthly_revenue"].astype(float)
    df["mom_growth_pct"] = df["monthly_revenue"].pct_change().fillna(0.0) * 100.0

    mean_rev = float(df["monthly_revenue"].mean())
    std_rev = float(df["monthly_revenue"].std(ddof=0)) or 1.0
    df["z_score"] = (df["monthly_revenue"] - mean_rev) / std_rev
    df["anomaly_flag"] = df["z_score"].apply(
        lambda z: "SPIKE" if z >= 1.5 else ("DIP" if z <= -1.5 else "NORMAL")
    )

    total_rev = float(df["monthly_revenue"].sum())
    total_orders = int(df["order_count"].sum())
    peak_row = df.loc[df["monthly_revenue"].idxmax()]
    anomalies = df[df["anomaly_flag"] != "NORMAL"]["sales_month"].tolist()

    table_rows = [
        {
            "sales_month": r["sales_month"],
            "order_count": int(r["order_count"]),
            "monthly_revenue": round(float(r["monthly_revenue"]), 2),
            "mom_growth_pct": round(float(r["mom_growth_pct"]), 1),
            "z_score": round(float(r["z_score"]), 2),
            "anomaly_flag": r["anomaly_flag"],
        }
        for _, r in df.iterrows()
    ]

    anomaly_text = (
        f" Statistical anomaly detected in {', '.join(anomalies)} (|z-score| >= 1.5)."
        if anomalies
        else " No statistical anomalies detected."
    )
    summary = (
        f"Analyzed {len(df)} months of sales: total revenue INR {total_rev:,.2f} across "
        f"{total_orders} orders. Peak month was {peak_row['sales_month']} "
        f"(INR {float(peak_row['monthly_revenue']):,.2f}).{anomaly_text}"
    )

    return ToolResult(
        tool_used="analyze_sales_trends",
        validated_sql=validated_sql,
        summary=summary,
        kpis=[
            KpiCard(label="Period Revenue", value=f"INR {total_rev:,.0f}", tone="positive"),
            KpiCard(label="Total Orders", value=str(total_orders), subtext=f"{len(df)} months"),
            KpiCard(
                label="Peak Month",
                value=str(peak_row["sales_month"]),
                subtext=f"INR {float(peak_row['monthly_revenue']):,.0f}",
                tone="positive",
            ),
            KpiCard(
                label="Anomalies",
                value=str(len(anomalies)),
                subtext=", ".join(anomalies) if anomalies else "Steady trend",
                tone="warning" if anomalies else "neutral",
            ),
        ],
        chart=ChartSeries(
            chart_type="line",
            title="Monthly Sales Revenue Trend (INR)",
            labels=df["sales_month"].tolist(),
            values=[round(float(v), 2) for v in df["monthly_revenue"].tolist()],
            unit="INR",
            anomalies=anomalies,
        ),
        table_columns=list(table_rows[0].keys()),
        table_rows=table_rows,
    )


def find_vendors(
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: RoleType,
    item_query: str = "",
    location_query: str = "",
) -> ToolResult:
    ok, err = authorize_tool(role, "find_vendors")
    if not ok:
        raise PermissionError(err)

    raw_sql = """
        SELECT v.vendor_code,
               v.vendor_name,
               v.city,
               v.region,
               v.rating,
               i.sku,
               i.item_name,
               vi.quoted_unit_price,
               vi.min_order_qty,
               vi.lead_time_days,
               vi.is_preferred
        FROM vendors v
        JOIN vendor_items vi ON v.vendor_id = vi.vendor_id
        JOIN items i ON vi.item_id = i.item_id
        WHERE v.is_active = 1
        ORDER BY vi.is_preferred DESC, v.rating DESC, vi.quoted_unit_price ASC
    """
    validated_sql, rows = _guarded_query(db, tenant_id, role, raw_sql)

    filtered = rows
    loc_norm = location_query.strip().lower()
    if loc_norm:
        ncr_cities = {"delhi", "new delhi", "noida", "gurugram", "gurgaon", "faridabad", "ghaziabad", "delhi ncr", "ncr"}
        if any(k in loc_norm for k in ("delhi", "ncr")):
            filtered = [
                r for r in filtered
                if str(r.get("region", "")).lower() == "delhi ncr"
                or str(r.get("city", "")).lower() in ncr_cities
            ]
        else:
            filtered = [
                r for r in filtered
                if loc_norm in str(r.get("city", "")).lower()
                or loc_norm in str(r.get("region", "")).lower()
            ]

    item_norm = item_query.strip().lower()
    if item_norm:
        tokens = [t for t in item_norm.replace("-", " ").split() if len(t) > 2]
        matched = [
            r for r in filtered
            if any(
                t in str(r.get("item_name", "")).lower()
                or t in str(r.get("sku", "")).lower()
                for t in tokens
            )
        ]
        if matched:
            filtered = matched

    if not filtered:
        return ToolResult(
            tool_used="find_vendors",
            validated_sql=validated_sql,
            summary="No matching active vendors were found for the specified item/location filters.",
            kpis=[],
            chart=None,
            table_columns=[],
            table_rows=[],
        )

    top_vendor = filtered[0]
    summary = (
        f"Found {len(filtered)} vendor quote(s)"
        + (f" in {location_query}" if location_query else "")
        + f". Top recommended supplier: {top_vendor['vendor_name']} ({top_vendor['city']}, "
        f"Rating {top_vendor['rating']}, Quote INR {top_vendor['quoted_unit_price']}, "
        f"Lead time {top_vendor['lead_time_days']} days)."
    )

    return ToolResult(
        tool_used="find_vendors",
        validated_sql=validated_sql,
        summary=summary,
        kpis=[
            KpiCard(label="Matched Quotes", value=str(len(filtered)), tone="positive"),
            KpiCard(
                label="Top Vendor",
                value=str(top_vendor["vendor_name"]),
                subtext=f"{top_vendor['city']} ({top_vendor['region']})",
            ),
            KpiCard(
                label="Best Price",
                value=f"INR {top_vendor['quoted_unit_price']}",
                subtext=str(top_vendor["sku"]),
                tone="positive",
            ),
            KpiCard(
                label="Lead Time",
                value=f"{top_vendor['lead_time_days']} days",
                subtext=f"Rating {top_vendor['rating']}/5",
            ),
        ],
        chart=ChartSeries(
            chart_type="bar",
            title="Quoted Unit Price by Vendor (INR)",
            labels=[f"{r['vendor_name']} ({r['sku']})" for r in filtered[:8]],
            values=[float(r["quoted_unit_price"]) for r in filtered[:8]],
            unit="INR",
        ),
        table_columns=list(filtered[0].keys()),
        table_rows=filtered,
    )


def forecast_stockout_risk(
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: RoleType,
) -> ToolResult:
    ok, err = authorize_tool(role, "forecast_stockout_risk")
    if not ok:
        raise PermissionError(err)

    inv_sql = """
        SELECT i.item_id,
               i.sku,
               i.item_name,
               i.category,
               i.item_type,
               i.reorder_level,
               i.safety_stock,
               i.lead_time_days,
               inv.quantity_on_hand,
               inv.reserved_qty
        FROM items i
        JOIN inventory inv ON i.item_id = inv.item_id
        WHERE i.is_active = 1
    """
    validated_sql, inv_rows = _guarded_query(db, tenant_id, role, inv_sql)

    # Compute indirect BOM consumption + direct item demand via permitted tables
    bom_sql = """
        SELECT bi.component_item_id AS item_id,
               SUM(bi.qty_per_unit * (1 + bi.scrap_factor_pct / 100.0)) AS bom_weight
        FROM bom_items bi
        GROUP BY bi.component_item_id
    """
    _, bom_rows = _guarded_query(db, tenant_id, role, bom_sql)
    bom_map = {int(r["item_id"]): float(r["bom_weight"]) for r in bom_rows}

    po_sql = """
        SELECT poi.item_id,
               SUM(poi.quantity) AS recent_ordered_qty
        FROM purchase_order_items poi
        JOIN purchase_orders po ON poi.po_id = po.po_id
        WHERE po.order_date >= DATE_SUB('2026-12-31', INTERVAL 180 DAY)
        GROUP BY poi.item_id
    """
    _, po_rows = _guarded_query(db, tenant_id, role, po_sql)
    po_map = {int(r["item_id"]): float(r["recent_ordered_qty"]) for r in po_rows}

    results: List[Dict[str, Any]] = []
    for r in inv_rows:
        item_id = int(r["item_id"])
        available = max(0, int(r["quantity_on_hand"]) - int(r["reserved_qty"]))
        reorder_level = int(r["reorder_level"])
        lead_time = int(r["lead_time_days"])

        # Statistical daily burn-rate estimate combining historical PO velocity & BOM demand intensity
        hist_daily = po_map.get(item_id, 0.0) / 180.0
        bom_pressure = bom_map.get(item_id, 0.0) * 0.45
        baseline_daily = max(0.35, hist_daily, bom_pressure, reorder_level / 45.0)

        days_of_cover = round(available / baseline_daily, 1)
        if available <= int(r["safety_stock"]) or days_of_cover <= lead_time:
            risk = "CRITICAL"
        elif available <= reorder_level or days_of_cover <= lead_time * 1.8:
            risk = "HIGH"
        elif days_of_cover <= lead_time * 3.0:
            risk = "MEDIUM"
        else:
            risk = "HEALTHY"

        suggested_order = max(0, int(np.ceil(baseline_daily * (lead_time + 30) - available)))
        results.append(
            {
                "sku": r["sku"],
                "item_name": r["item_name"],
                "available_stock": available,
                "reorder_level": reorder_level,
                "lead_time_days": lead_time,
                "est_daily_burn": round(baseline_daily, 2),
                "days_of_cover": days_of_cover,
                "risk_level": risk,
                "recommended_reorder_qty": suggested_order if risk in {"CRITICAL", "HIGH"} else 0,
            }
        )

    risk_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "HEALTHY": 3}
    results.sort(key=lambda x: (risk_order[x["risk_level"]], x["days_of_cover"]))

    at_risk = [r for r in results if r["risk_level"] in {"CRITICAL", "HIGH"}]
    top = results[0] if results else None
    summary = (
        f"Stockout forecast evaluated {len(results)} items: {len(at_risk)} item(s) are at CRITICAL/HIGH stockout risk. "
        + (
            f"Most urgent: {top['item_name']} ({top['sku']}) with {top['available_stock']} available units "
            f"(~{top['days_of_cover']} days of cover vs. {top['lead_time_days']}-day supplier lead time)."
            if top
            else ""
        )
    )

    return ToolResult(
        tool_used="forecast_stockout_risk",
        validated_sql=validated_sql,
        summary=summary,
        kpis=[
            KpiCard(
                label="Critical / High Risk",
                value=str(len(at_risk)),
                subtext=f"out of {len(results)} items",
                tone="danger" if at_risk else "positive",
            ),
            KpiCard(
                label="Most Urgent SKU",
                value=top["sku"] if top else "-",
                subtext=f"{top['days_of_cover']} days cover" if top else "",
                tone="danger" if top and top["risk_level"] == "CRITICAL" else "warning",
            ),
            KpiCard(
                label="Suggested Reorder",
                value=f"{top['recommended_reorder_qty']} units" if top else "0",
                subtext=top["item_name"] if top else "",
            ),
        ],
        chart=ChartSeries(
            chart_type="bar",
            title="Projected Days of Stock Cover (Lowest First)",
            labels=[r["sku"] for r in results[:8]],
            values=[float(r["days_of_cover"]) for r in results[:8]],
            unit="Days",
        ),
        table_columns=list(results[0].keys()) if results else [],
        table_rows=results,
    )


def suggest_bom(
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: RoleType,
    product_query: str = "",
    batch_size: int = 10,
) -> ToolResult:
    ok, err = authorize_tool(role, "suggest_bom")
    if not ok:
        raise PermissionError(err)

    raw_sql = """
        SELECT b.bom_code,
               b.version,
               fg.sku AS finished_sku,
               fg.item_name AS finished_product,
               comp.sku AS component_sku,
               comp.item_name AS component_name,
               bi.qty_per_unit,
               bi.scrap_factor_pct,
               comp.unit_cost,
               (inv.quantity_on_hand - inv.reserved_qty) AS available_stock,
               v.vendor_name AS preferred_vendor,
               v.city AS vendor_city,
               vi.quoted_unit_price
        FROM boms b
        JOIN items fg ON b.finished_item_id = fg.item_id
        JOIN bom_items bi ON b.bom_id = bi.bom_id
        JOIN items comp ON bi.component_item_id = comp.item_id
        LEFT JOIN inventory inv ON comp.item_id = inv.item_id
        LEFT JOIN vendor_items vi ON comp.item_id = vi.item_id AND vi.is_preferred = 1
        LEFT JOIN vendors v ON vi.vendor_id = v.vendor_id
        WHERE b.is_active = 1
        ORDER BY b.bom_id ASC, bi.bom_item_id ASC
    """
    validated_sql, rows = _guarded_query(db, tenant_id, role, raw_sql)

    filtered = rows
    q = product_query.strip().lower()
    if q:
        tokens = [t for t in q.replace("-", " ").split() if len(t) > 2 and t not in {"bom", "suggest", "product", "for"}]
        matched = [
            r for r in rows
            if any(
                t in str(r.get("finished_product", "")).lower()
                or t in str(r.get("finished_sku", "")).lower()
                or t in str(r.get("bom_code", "")).lower()
                for t in tokens
            )
        ]
        if matched:
            first_bom = matched[0]["bom_code"]
            filtered = [r for r in matched if r["bom_code"] == first_bom]
    if filtered == rows and rows:
        first_bom = rows[0]["bom_code"]
        filtered = [r for r in rows if r["bom_code"] == first_bom]

    if not filtered:
        return ToolResult(
            tool_used="suggest_bom",
            validated_sql=validated_sql,
            summary="No active Bill of Materials found for this tenant.",
            kpis=[],
            chart=None,
            table_columns=[],
            table_rows=[],
        )

    enriched = []
    total_unit_bom_cost = 0.0
    shortages = 0
    for r in filtered:
        effective_qty = float(r["qty_per_unit"]) * (1.0 + float(r["scrap_factor_pct"]) / 100.0)
        batch_req = round(effective_qty * batch_size, 2)
        avail = float(r.get("available_stock") or 0.0)
        shortage = max(0.0, round(batch_req - avail, 2))
        if shortage > 0:
            shortages += 1
        cost_val = float(r.get("quoted_unit_price") or r.get("unit_cost") or 0.0)
        total_unit_bom_cost += effective_qty * cost_val
        enriched.append(
            {
                "component_sku": r["component_sku"],
                "component_name": r["component_name"],
                "qty_per_unit": float(r["qty_per_unit"]),
                "scrap_pct": float(r["scrap_factor_pct"]),
                f"req_for_{batch_size}_units": batch_req,
                "available_stock": avail,
                "shortage_qty": shortage,
                "preferred_vendor": r.get("preferred_vendor") or "TBD",
                "vendor_city": r.get("vendor_city") or "-",
            }
        )

    header = filtered[0]
    summary = (
        f"BOM {header['bom_code']} ({header['version']}) for {header['finished_product']} ({header['finished_sku']}): "
        f"{len(enriched)} components, estimated material cost INR {total_unit_bom_cost:,.2f}/unit. "
        f"For a {batch_size}-unit batch, {shortages} component(s) have stock shortages requiring PO placement."
    )

    return ToolResult(
        tool_used="suggest_bom",
        validated_sql=validated_sql,
        summary=summary,
        kpis=[
            KpiCard(label="BOM Code", value=str(header["bom_code"]), subtext=str(header["finished_sku"])),
            KpiCard(label="Components", value=str(len(enriched)), subtext=f"Batch size {batch_size}"),
            KpiCard(
                label="Est. BOM Cost/Unit",
                value=f"INR {total_unit_bom_cost:,.0f}",
                tone="positive",
            ),
            KpiCard(
                label="Batch Shortages",
                value=str(shortages),
                subtext="Components to procure" if shortages else "Ready to build",
                tone="warning" if shortages else "positive",
            ),
        ],
        chart=ChartSeries(
            chart_type="bar",
            title=f"BOM Component Requirement ({batch_size} Units) vs Available",
            labels=[r["component_sku"] for r in enriched],
            values=[float(r[f"req_for_{batch_size}_units"]) for r in enriched],
            unit="Qty",
        ),
        table_columns=list(enriched[0].keys()),
        table_rows=enriched,
    )


def inventory_summary_view(
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: RoleType,
) -> ToolResult:
    ok, err = authorize_tool(role, "inventory_summary_view")
    if not ok:
        raise PermissionError(err)

    raw_sql = """
        SELECT i.sku,
               i.item_name,
               i.category,
               i.item_type,
               inv.warehouse_code,
               inv.warehouse_city,
               inv.quantity_on_hand,
               inv.reserved_qty,
               i.reorder_level
        FROM items i
        JOIN inventory inv ON i.item_id = inv.item_id
        WHERE i.is_active = 1
        ORDER BY (inv.quantity_on_hand - inv.reserved_qty) ASC
    """
    validated_sql, rows = _guarded_query(db, tenant_id, role, raw_sql)

    low_count = sum(
        1 for r in rows if (int(r["quantity_on_hand"]) - int(r["reserved_qty"])) <= int(r["reorder_level"])
    )
    summary = (
        f"Inventory summary covers {len(rows)} active SKU(s) with {low_count} item(s) at or below reorder threshold "
        f"(financial unit costs excluded per '{role}' role policy)."
    )

    return ToolResult(
        tool_used="inventory_summary_view",
        validated_sql=validated_sql,
        summary=summary,
        kpis=[
            KpiCard(label="Active SKUs", value=str(len(rows))),
            KpiCard(
                label="Low Stock Alerts",
                value=str(low_count),
                tone="warning" if low_count else "positive",
            ),
        ],
        chart=ChartSeries(
            chart_type="bar",
            title="Quantity on Hand by SKU",
            labels=[r["sku"] for r in rows[:10]],
            values=[float(r["quantity_on_hand"]) for r in rows[:10]],
            unit="Units",
        ),
        table_columns=list(rows[0].keys()) if rows else [],
        table_rows=rows,
    )


def run_validated_sql(
    db: TenantDatabaseRouter,
    tenant_id: str,
    role: RoleType,
    sql: str,
) -> ToolResult:
    ok, err = authorize_tool(role, "query_erp_sql")
    if not ok:
        raise PermissionError(err)

    validated_sql, rows = _guarded_query(db, tenant_id, role, sql)
    return ToolResult(
        tool_used="query_erp_sql",
        validated_sql=validated_sql,
        summary=f"Executed validated read-only SQL query and returned {len(rows)} row(s).",
        kpis=[KpiCard(label="Returned Rows", value=str(len(rows)), tone="positive")],
        chart=None,
        table_columns=list(rows[0].keys()) if rows else [],
        table_rows=rows,
    )
