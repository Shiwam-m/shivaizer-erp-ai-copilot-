package com.shivaizer.copilot.service;

import com.shivaizer.copilot.security.AuthenticatedUser;
import com.shivaizer.copilot.security.RbacPolicyService;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class ErpService {

    private final JdbcTemplate tenantJdbc;
    private final RbacPolicyService rbacPolicy;

    public ErpService(
            @Qualifier("tenantJdbcTemplate") JdbcTemplate tenantJdbc,
            RbacPolicyService rbacPolicy
    ) {
        this.tenantJdbc = tenantJdbc;
        this.rbacPolicy = rbacPolicy;
    }

    public Map<String, Object> getRoleScopedOverview(AuthenticatedUser user) {
        Map<String, Object> overview = new LinkedHashMap<>();
        overview.put("tenantId", user.tenantId());
        overview.put("tenantName", user.tenantName());
        overview.put("dbName", user.dbName());
        overview.put("role", user.role());

        Map<String, Object> invSummary = tenantJdbc.queryForMap(
                """
                SELECT COUNT(*) AS total_skus,
                       COALESCE(SUM(inv.quantity_on_hand - inv.reserved_qty), 0) AS net_available_units,
                       SUM(CASE WHEN (inv.quantity_on_hand - inv.reserved_qty) <= i.reorder_level THEN 1 ELSE 0 END) AS low_stock_count
                FROM items i
                JOIN inventory inv ON i.item_id = inv.item_id
                WHERE i.is_active = TRUE
                """
        );
        overview.put("inventorySummary", invSummary);

        if (rbacPolicy.isAllowed(user.role(), RbacPolicyService.Module.SALES)) {
            Map<String, Object> salesSummary = tenantJdbc.queryForMap(
                    """
                    SELECT COUNT(*) AS total_orders,
                           COALESCE(SUM(total_amount), 0) AS total_revenue
                    FROM sales_orders
                    WHERE status <> 'CANCELLED'
                    """
            );
            overview.put("salesSummary", salesSummary);
        }

        if (rbacPolicy.isAllowed(user.role(), RbacPolicyService.Module.PURCHASES)) {
            Map<String, Object> purchaseSummary = tenantJdbc.queryForMap(
                    """
                    SELECT COUNT(*) AS total_pos,
                           COALESCE(SUM(total_amount), 0) AS total_spend
                    FROM purchase_orders
                    """
            );
            overview.put("purchaseSummary", purchaseSummary);
        }

        if (rbacPolicy.isAllowed(user.role(), RbacPolicyService.Module.VENDORS)) {
            Integer vendorCount = tenantJdbc.queryForObject(
                    "SELECT COUNT(*) FROM vendors WHERE is_active = TRUE", Integer.class
            );
            overview.put("activeVendors", vendorCount != null ? vendorCount : 0);
        }

        return overview;
    }

    public List<Map<String, Object>> getInventory(AuthenticatedUser user) {
        boolean showCost = rbacPolicy.canViewFinancialCosts(user.role());
        boolean showSell = rbacPolicy.canViewSellingPrices(user.role());

        StringBuilder cols = new StringBuilder(
                "i.sku, i.item_name, i.category, i.item_type, inv.warehouse_city, inv.quantity_on_hand, inv.reserved_qty, i.reorder_level, i.lead_time_days"
        );
        if (showCost) {
            cols.append(", i.unit_cost");
        }
        if (showSell) {
            cols.append(", i.selling_price");
        }
        return tenantJdbc.queryForList(
                "SELECT " + cols + " FROM items i JOIN inventory inv ON i.item_id = inv.item_id WHERE i.is_active = TRUE ORDER BY i.item_id ASC"
        );
    }

    public List<Map<String, Object>> getSalesOrders() {
        return tenantJdbc.queryForList(
                """
                SELECT so.so_number, c.customer_name, c.city, so.order_date, so.status, so.total_amount, so.sales_rep
                FROM sales_orders so
                JOIN customers c ON so.customer_id = c.customer_id
                ORDER BY so.order_date DESC
                LIMIT 50
                """
        );
    }

    public List<Map<String, Object>> getPurchaseOrders() {
        return tenantJdbc.queryForList(
                """
                SELECT po.po_number, v.vendor_name, v.city, po.order_date, po.expected_date, po.status, po.total_amount, po.buyer_name
                FROM purchase_orders po
                JOIN vendors v ON po.vendor_id = v.vendor_id
                ORDER BY po.order_date DESC
                LIMIT 50
                """
        );
    }

    public List<Map<String, Object>> getVendors() {
        return tenantJdbc.queryForList(
                """
                SELECT v.vendor_code, v.vendor_name, v.city, v.region, v.rating,
                       i.sku, i.item_name, vi.quoted_unit_price, vi.lead_time_days, vi.is_preferred
                FROM vendors v
                JOIN vendor_items vi ON v.vendor_id = vi.vendor_id
                JOIN items i ON vi.item_id = i.item_id
                WHERE v.is_active = TRUE
                ORDER BY vi.is_preferred DESC, v.rating DESC
                """
        );
    }
}
