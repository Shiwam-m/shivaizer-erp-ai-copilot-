package com.shivaizer.copilot;

import com.shivaizer.copilot.config.TenantRoutingDataSource;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

import javax.sql.DataSource;
import java.util.HashMap;
import java.util.Map;

@TestConfiguration
@Profile("test")
public class TestDataSourceConfig {

    private DataSource h2Pool(String dbName) {
        DriverManagerDataSource ds = new DriverManagerDataSource();
        ds.setDriverClassName("org.h2.Driver");
        ds.setUrl("jdbc:h2:mem:" + dbName + ";MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1");
        ds.setUsername("sa");
        ds.setPassword("");
        return ds;
    }

    @Bean(name = "controlDataSource")
    public DataSource controlDataSource() {
        DataSource ds = h2Pool("control_test");
        JdbcTemplate jdbc = new JdbcTemplate(ds);
        jdbc.execute("""
            CREATE TABLE IF NOT EXISTS tenants (
                tenant_id VARCHAR(64) PRIMARY KEY,
                tenant_name VARCHAR(150) NOT NULL,
                db_name VARCHAR(64) NOT NULL,
                industry VARCHAR(100) NOT NULL,
                headquarters_city VARCHAR(100) NOT NULL,
                is_active BOOLEAN DEFAULT TRUE
            )
        """);
        jdbc.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                tenant_id VARCHAR(64) NOT NULL,
                username VARCHAR(80) NOT NULL UNIQUE,
                email VARCHAR(150) NOT NULL,
                full_name VARCHAR(150) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(32) NOT NULL,
                is_active BOOLEAN DEFAULT TRUE
            )
        """);
        jdbc.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                audit_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                request_id VARCHAR(64) NOT NULL,
                user_id INT NULL,
                username VARCHAR(80) NOT NULL,
                tenant_id VARCHAR(64) NOT NULL,
                role VARCHAR(32) NOT NULL,
                endpoint VARCHAR(150) NOT NULL,
                natural_language_prompt TEXT NULL,
                tool_used VARCHAR(100) NULL,
                generated_sql TEXT NULL,
                decision VARCHAR(32) NOT NULL,
                block_reason VARCHAR(500) NULL,
                row_count INT DEFAULT 0,
                latency_ms INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """);

        jdbc.execute("DELETE FROM audit_logs");
        jdbc.execute("DELETE FROM users");
        jdbc.execute("DELETE FROM tenants");

        jdbc.update("INSERT INTO tenants VALUES ('tenant_alpha', 'Apex Precision Mfg', 'shivaizer_tenant_alpha', 'Hydraulics', 'Noida', TRUE)");
        jdbc.update("INSERT INTO tenants VALUES ('tenant_beta', 'Horizon Electro-Retail', 'shivaizer_tenant_beta', 'Solar', 'Mumbai', TRUE)");

        BCryptPasswordEncoder enc = new BCryptPasswordEncoder();
        String alphaHash = enc.encode("Alpha@2026");
        String betaHash = enc.encode("Beta@2026");

        jdbc.update("INSERT INTO users (tenant_id, username, email, full_name, password_hash, role, is_active) VALUES ('tenant_alpha', 'alpha_admin', 'a@a.in', 'Alpha Admin', ?, 'ADMIN', TRUE)", alphaHash);
        jdbc.update("INSERT INTO users (tenant_id, username, email, full_name, password_hash, role, is_active) VALUES ('tenant_alpha', 'alpha_sales', 's@a.in', 'Alpha Sales', ?, 'SALES', TRUE)", alphaHash);
        jdbc.update("INSERT INTO users (tenant_id, username, email, full_name, password_hash, role, is_active) VALUES ('tenant_alpha', 'alpha_purchase', 'p@a.in', 'Alpha Purchase', ?, 'PURCHASE', TRUE)", alphaHash);
        jdbc.update("INSERT INTO users (tenant_id, username, email, full_name, password_hash, role, is_active) VALUES ('tenant_alpha', 'alpha_viewer', 'v@a.in', 'Alpha Viewer', ?, 'VIEWER', TRUE)", alphaHash);
        jdbc.update("INSERT INTO users (tenant_id, username, email, full_name, password_hash, role, is_active) VALUES ('tenant_beta', 'beta_admin', 'a@b.in', 'Beta Admin', ?, 'ADMIN', TRUE)", betaHash);

        return ds;
    }

    @Bean(name = "controlJdbcTemplate")
    public JdbcTemplate controlJdbcTemplate(@Qualifier("controlDataSource") DataSource ds) {
        return new JdbcTemplate(ds);
    }

    private void seedTenantDb(DataSource ds, String sku, String itemName, String customer, String vendor, String city) {
        JdbcTemplate jdbc = new JdbcTemplate(ds);
        jdbc.execute("CREATE TABLE IF NOT EXISTS items (item_id INT PRIMARY KEY, sku VARCHAR(64), item_name VARCHAR(150), category VARCHAR(80), item_type VARCHAR(40), unit_cost DECIMAL(12,2), selling_price DECIMAL(12,2), reorder_level INT, lead_time_days INT, is_active BOOLEAN)");
        jdbc.execute("CREATE TABLE IF NOT EXISTS inventory (inventory_id INT PRIMARY KEY, item_id INT, warehouse_city VARCHAR(80), quantity_on_hand INT, reserved_qty INT)");
        jdbc.execute("CREATE TABLE IF NOT EXISTS customers (customer_id INT PRIMARY KEY, customer_name VARCHAR(150), city VARCHAR(80))");
        jdbc.execute("CREATE TABLE IF NOT EXISTS sales_orders (so_id INT PRIMARY KEY, so_number VARCHAR(64), customer_id INT, order_date DATE, status VARCHAR(32), total_amount DECIMAL(14,2), sales_rep VARCHAR(100))");
        jdbc.execute("CREATE TABLE IF NOT EXISTS vendors (vendor_id INT PRIMARY KEY, vendor_code VARCHAR(64), vendor_name VARCHAR(150), city VARCHAR(80), region VARCHAR(80), rating DECIMAL(3,2), is_active BOOLEAN)");
        jdbc.execute("CREATE TABLE IF NOT EXISTS vendor_items (vendor_item_id INT PRIMARY KEY, vendor_id INT, item_id INT, quoted_unit_price DECIMAL(12,2), lead_time_days INT, is_preferred BOOLEAN)");
        jdbc.execute("CREATE TABLE IF NOT EXISTS purchase_orders (po_id INT PRIMARY KEY, po_number VARCHAR(64), vendor_id INT, order_date DATE, expected_date DATE, status VARCHAR(32), total_amount DECIMAL(14,2), buyer_name VARCHAR(100))");

        jdbc.execute("DELETE FROM purchase_orders");
        jdbc.execute("DELETE FROM vendor_items");
        jdbc.execute("DELETE FROM vendors");
        jdbc.execute("DELETE FROM sales_orders");
        jdbc.execute("DELETE FROM customers");
        jdbc.execute("DELETE FROM inventory");
        jdbc.execute("DELETE FROM items");

        jdbc.update("INSERT INTO items VALUES (1, ?, ?, 'Core', 'FINISHED_GOOD', 1000.00, 1800.00, 50, 7, TRUE)", sku, itemName);
        jdbc.update("INSERT INTO inventory VALUES (1, 1, ?, 35, 5)", city);
        jdbc.update("INSERT INTO customers VALUES (1, ?, ?)", customer, city);
        jdbc.update("INSERT INTO sales_orders VALUES (1, 'SO-100', 1, '2026-11-15', 'DELIVERED', 450000.00, 'Rep')");
        jdbc.update("INSERT INTO vendors VALUES (1, 'V-01', ?, ?, 'Delhi NCR', 4.80, TRUE)", vendor, city);
        jdbc.update("INSERT INTO vendor_items VALUES (1, 1, 1, 950.00, 7, TRUE)");
        jdbc.update("INSERT INTO purchase_orders VALUES (1, 'PO-100', 1, '2026-11-10', '2026-11-20', 'RECEIVED', 120000.00, 'Buyer')");
    }

    @Bean(name = "tenantRoutingDataSource")
    public DataSource tenantRoutingDataSource() {
        DataSource alpha = h2Pool("alpha_test");
        DataSource beta = h2Pool("beta_test");
        seedTenantDb(alpha, "FG-HPX1", "Hydraulic Pump X1", "Bharat Heavy Engineering", "Noida Bearings Pvt Ltd", "Noida");
        seedTenantDb(beta, "BETA-INV-5KW", "Solar Smart Inverter 5KW", "Sentinel_Beta_Customer_XYZ", "Thane Power Semi", "Mumbai");

        TenantRoutingDataSource router = new TenantRoutingDataSource();
        Map<Object, Object> targets = new HashMap<>();
        targets.put("tenant_alpha", alpha);
        targets.put("tenant_beta", beta);
        router.setTargetDataSources(targets);
        router.setDefaultTargetDataSource(alpha);
        router.afterPropertiesSet();
        return router;
    }

    @Bean(name = "tenantJdbcTemplate")
    public JdbcTemplate tenantJdbcTemplate(@Qualifier("tenantRoutingDataSource") DataSource ds) {
        return new JdbcTemplate(ds);
    }
}
