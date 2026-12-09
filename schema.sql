-- ==============================================================================
-- Shivaizer ERP AI Copilot - Multi-Tenant MySQL 8.0 Schema
-- Architecture: Control Database + Separate ERP Database Per Tenant
-- ==============================================================================

-- 1. Control & Security Database
DROP DATABASE IF EXISTS shivaizer_control;
CREATE DATABASE shivaizer_control CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE shivaizer_control;

CREATE TABLE tenants (
    tenant_id VARCHAR(64) PRIMARY KEY,
    tenant_name VARCHAR(150) NOT NULL,
    db_name VARCHAR(64) NOT NULL UNIQUE,
    industry VARCHAR(100) NOT NULL,
    headquarters_city VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    tenant_id VARCHAR(64) NOT NULL,
    username VARCHAR(80) NOT NULL UNIQUE,
    email VARCHAR(150) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('ADMIN', 'SALES', 'PURCHASE', 'VIEWER') NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_users_tenant FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id),
    INDEX idx_users_tenant_role (tenant_id, role)
) ENGINE=InnoDB;

CREATE TABLE audit_logs (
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
    decision ENUM('ALLOWED', 'BLOCKED') NOT NULL,
    block_reason VARCHAR(500) NULL,
    row_count INT NOT NULL DEFAULT 0,
    latency_ms INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_tenant_created (tenant_id, created_at DESC),
    INDEX idx_audit_decision (decision, created_at DESC)
) ENGINE=InnoDB;

-- ==============================================================================
-- 2. Tenant Alpha Database (Apex Precision Manufacturing Pvt Ltd)
-- ==============================================================================
DROP DATABASE IF EXISTS shivaizer_tenant_alpha;
CREATE DATABASE shivaizer_tenant_alpha CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE shivaizer_tenant_alpha;

CREATE TABLE items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    sku VARCHAR(64) NOT NULL UNIQUE,
    item_name VARCHAR(150) NOT NULL,
    category VARCHAR(80) NOT NULL,
    item_type ENUM('FINISHED_GOOD', 'RAW_MATERIAL', 'COMPONENT') NOT NULL,
    uom VARCHAR(24) NOT NULL DEFAULT 'PCS',
    unit_cost DECIMAL(12, 2) NOT NULL,
    selling_price DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    reorder_level INT NOT NULL DEFAULT 50,
    safety_stock INT NOT NULL DEFAULT 25,
    lead_time_days INT NOT NULL DEFAULT 7,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    INDEX idx_items_category (category),
    INDEX idx_items_type (item_type)
) ENGINE=InnoDB;

CREATE TABLE inventory (
    inventory_id INT AUTO_INCREMENT PRIMARY KEY,
    item_id INT NOT NULL,
    warehouse_code VARCHAR(32) NOT NULL,
    warehouse_city VARCHAR(80) NOT NULL,
    quantity_on_hand INT NOT NULL DEFAULT 0,
    reserved_qty INT NOT NULL DEFAULT 0,
    last_restocked_at DATE NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_inv_item FOREIGN KEY (item_id) REFERENCES items(item_id),
    UNIQUE KEY uq_item_warehouse (item_id, warehouse_code)
) ENGINE=InnoDB;

CREATE TABLE boms (
    bom_id INT AUTO_INCREMENT PRIMARY KEY,
    finished_item_id INT NOT NULL,
    bom_code VARCHAR(64) NOT NULL UNIQUE,
    version VARCHAR(16) NOT NULL DEFAULT 'v1.0',
    notes VARCHAR(255) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_boms_finished FOREIGN KEY (finished_item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

CREATE TABLE bom_items (
    bom_item_id INT AUTO_INCREMENT PRIMARY KEY,
    bom_id INT NOT NULL,
    component_item_id INT NOT NULL,
    qty_per_unit DECIMAL(10, 2) NOT NULL,
    scrap_factor_pct DECIMAL(5, 2) NOT NULL DEFAULT 2.00,
    CONSTRAINT fk_bom_items_bom FOREIGN KEY (bom_id) REFERENCES boms(bom_id),
    CONSTRAINT fk_bom_items_comp FOREIGN KEY (component_item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

CREATE TABLE vendors (
    vendor_id INT AUTO_INCREMENT PRIMARY KEY,
    vendor_code VARCHAR(64) NOT NULL UNIQUE,
    vendor_name VARCHAR(150) NOT NULL,
    city VARCHAR(80) NOT NULL,
    region VARCHAR(80) NOT NULL,
    state VARCHAR(80) NOT NULL,
    rating DECIMAL(3, 2) NOT NULL DEFAULT 4.50,
    payment_terms VARCHAR(64) NOT NULL DEFAULT 'Net 30',
    gstin VARCHAR(20) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    INDEX idx_vendors_region_city (region, city)
) ENGINE=InnoDB;

CREATE TABLE vendor_items (
    vendor_item_id INT AUTO_INCREMENT PRIMARY KEY,
    vendor_id INT NOT NULL,
    item_id INT NOT NULL,
    quoted_unit_price DECIMAL(12, 2) NOT NULL,
    min_order_qty INT NOT NULL DEFAULT 10,
    lead_time_days INT NOT NULL DEFAULT 7,
    is_preferred BOOLEAN NOT NULL DEFAULT FALSE,
    last_quoted_at DATE NOT NULL,
    CONSTRAINT fk_vi_vendor FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id),
    CONSTRAINT fk_vi_item FOREIGN KEY (item_id) REFERENCES items(item_id),
    UNIQUE KEY uq_vendor_item (vendor_id, item_id)
) ENGINE=InnoDB;

CREATE TABLE customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_code VARCHAR(64) NOT NULL UNIQUE,
    customer_name VARCHAR(150) NOT NULL,
    segment VARCHAR(64) NOT NULL,
    city VARCHAR(80) NOT NULL,
    region VARCHAR(80) NOT NULL,
    gstin VARCHAR(20) NOT NULL,
    credit_limit DECIMAL(14, 2) NOT NULL DEFAULT 500000.00
) ENGINE=InnoDB;

CREATE TABLE sales_orders (
    so_id INT AUTO_INCREMENT PRIMARY KEY,
    so_number VARCHAR(64) NOT NULL UNIQUE,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    status ENUM('CONFIRMED', 'SHIPPED', 'DELIVERED', 'CANCELLED') NOT NULL DEFAULT 'DELIVERED',
    total_amount DECIMAL(14, 2) NOT NULL,
    sales_rep VARCHAR(100) NOT NULL,
    CONSTRAINT fk_so_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    INDEX idx_so_order_date (order_date)
) ENGINE=InnoDB;

CREATE TABLE sales_order_items (
    so_item_id INT AUTO_INCREMENT PRIMARY KEY,
    so_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(12, 2) NOT NULL,
    line_total DECIMAL(14, 2) NOT NULL,
    CONSTRAINT fk_soi_so FOREIGN KEY (so_id) REFERENCES sales_orders(so_id),
    CONSTRAINT fk_soi_item FOREIGN KEY (item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

CREATE TABLE purchase_orders (
    po_id INT AUTO_INCREMENT PRIMARY KEY,
    po_number VARCHAR(64) NOT NULL UNIQUE,
    vendor_id INT NOT NULL,
    order_date DATE NOT NULL,
    expected_date DATE NOT NULL,
    status ENUM('DRAFT', 'APPROVED', 'IN_TRANSIT', 'RECEIVED') NOT NULL DEFAULT 'RECEIVED',
    total_amount DECIMAL(14, 2) NOT NULL,
    buyer_name VARCHAR(100) NOT NULL,
    CONSTRAINT fk_po_vendor FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id),
    INDEX idx_po_order_date (order_date)
) ENGINE=InnoDB;

CREATE TABLE purchase_order_items (
    po_item_id INT AUTO_INCREMENT PRIMARY KEY,
    po_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_cost DECIMAL(12, 2) NOT NULL,
    line_total DECIMAL(14, 2) NOT NULL,
    CONSTRAINT fk_poi_po FOREIGN KEY (po_id) REFERENCES purchase_orders(po_id),
    CONSTRAINT fk_poi_item FOREIGN KEY (item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

-- ==============================================================================
-- 3. Tenant Beta Database (Horizon Electro-Retail Distributors Ltd)
--    Physically isolated schema with identical structure
-- ==============================================================================
DROP DATABASE IF EXISTS shivaizer_tenant_beta;
CREATE DATABASE shivaizer_tenant_beta CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE shivaizer_tenant_beta;

CREATE TABLE items LIKE shivaizer_tenant_alpha.items;
CREATE TABLE inventory (
    inventory_id INT AUTO_INCREMENT PRIMARY KEY,
    item_id INT NOT NULL,
    warehouse_code VARCHAR(32) NOT NULL,
    warehouse_city VARCHAR(80) NOT NULL,
    quantity_on_hand INT NOT NULL DEFAULT 0,
    reserved_qty INT NOT NULL DEFAULT 0,
    last_restocked_at DATE NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_beta_inv_item FOREIGN KEY (item_id) REFERENCES items(item_id),
    UNIQUE KEY uq_beta_item_warehouse (item_id, warehouse_code)
) ENGINE=InnoDB;

CREATE TABLE boms (
    bom_id INT AUTO_INCREMENT PRIMARY KEY,
    finished_item_id INT NOT NULL,
    bom_code VARCHAR(64) NOT NULL UNIQUE,
    version VARCHAR(16) NOT NULL DEFAULT 'v1.0',
    notes VARCHAR(255) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_beta_boms_finished FOREIGN KEY (finished_item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

CREATE TABLE bom_items (
    bom_item_id INT AUTO_INCREMENT PRIMARY KEY,
    bom_id INT NOT NULL,
    component_item_id INT NOT NULL,
    qty_per_unit DECIMAL(10, 2) NOT NULL,
    scrap_factor_pct DECIMAL(5, 2) NOT NULL DEFAULT 2.00,
    CONSTRAINT fk_beta_bom_items_bom FOREIGN KEY (bom_id) REFERENCES boms(bom_id),
    CONSTRAINT fk_beta_bom_items_comp FOREIGN KEY (component_item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

CREATE TABLE vendors LIKE shivaizer_tenant_alpha.vendors;
CREATE TABLE vendor_items (
    vendor_item_id INT AUTO_INCREMENT PRIMARY KEY,
    vendor_id INT NOT NULL,
    item_id INT NOT NULL,
    quoted_unit_price DECIMAL(12, 2) NOT NULL,
    min_order_qty INT NOT NULL DEFAULT 10,
    lead_time_days INT NOT NULL DEFAULT 7,
    is_preferred BOOLEAN NOT NULL DEFAULT FALSE,
    last_quoted_at DATE NOT NULL,
    CONSTRAINT fk_beta_vi_vendor FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id),
    CONSTRAINT fk_beta_vi_item FOREIGN KEY (item_id) REFERENCES items(item_id),
    UNIQUE KEY uq_beta_vendor_item (vendor_id, item_id)
) ENGINE=InnoDB;

CREATE TABLE customers LIKE shivaizer_tenant_alpha.customers;
CREATE TABLE sales_orders (
    so_id INT AUTO_INCREMENT PRIMARY KEY,
    so_number VARCHAR(64) NOT NULL UNIQUE,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    status ENUM('CONFIRMED', 'SHIPPED', 'DELIVERED', 'CANCELLED') NOT NULL DEFAULT 'DELIVERED',
    total_amount DECIMAL(14, 2) NOT NULL,
    sales_rep VARCHAR(100) NOT NULL,
    CONSTRAINT fk_beta_so_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    INDEX idx_beta_so_order_date (order_date)
) ENGINE=InnoDB;

CREATE TABLE sales_order_items (
    so_item_id INT AUTO_INCREMENT PRIMARY KEY,
    so_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(12, 2) NOT NULL,
    line_total DECIMAL(14, 2) NOT NULL,
    CONSTRAINT fk_beta_soi_so FOREIGN KEY (so_id) REFERENCES sales_orders(so_id),
    CONSTRAINT fk_beta_soi_item FOREIGN KEY (item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

CREATE TABLE purchase_orders (
    po_id INT AUTO_INCREMENT PRIMARY KEY,
    po_number VARCHAR(64) NOT NULL UNIQUE,
    vendor_id INT NOT NULL,
    order_date DATE NOT NULL,
    expected_date DATE NOT NULL,
    status ENUM('DRAFT', 'APPROVED', 'IN_TRANSIT', 'RECEIVED') NOT NULL DEFAULT 'RECEIVED',
    total_amount DECIMAL(14, 2) NOT NULL,
    buyer_name VARCHAR(100) NOT NULL,
    CONSTRAINT fk_beta_po_vendor FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id),
    INDEX idx_beta_po_order_date (order_date)
) ENGINE=InnoDB;

CREATE TABLE purchase_order_items (
    po_item_id INT AUTO_INCREMENT PRIMARY KEY,
    po_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_cost DECIMAL(12, 2) NOT NULL,
    line_total DECIMAL(14, 2) NOT NULL,
    CONSTRAINT fk_beta_poi_po FOREIGN KEY (po_id) REFERENCES purchase_orders(po_id),
    CONSTRAINT fk_beta_poi_item FOREIGN KEY (item_id) REFERENCES items(item_id)
) ENGINE=InnoDB;

-- ==============================================================================
-- 4. Least-Privilege Read-Only MySQL Accounts (Defense-in-Depth Isolation)
--    Each AI Service pool can ONLY SELECT from its single assigned tenant DB.
-- ==============================================================================
DROP USER IF EXISTS 'copilot_alpha'@'localhost';
DROP USER IF EXISTS 'copilot_alpha'@'127.0.0.1';
DROP USER IF EXISTS 'copilot_beta'@'localhost';
DROP USER IF EXISTS 'copilot_beta'@'127.0.0.1';

CREATE USER 'copilot_alpha'@'localhost' IDENTIFIED BY 'AlphaReadOnly!2026';
CREATE USER 'copilot_alpha'@'127.0.0.1' IDENTIFIED BY 'AlphaReadOnly!2026';
GRANT SELECT ON shivaizer_tenant_alpha.* TO 'copilot_alpha'@'localhost', 'copilot_alpha'@'127.0.0.1';

CREATE USER 'copilot_beta'@'localhost' IDENTIFIED BY 'BetaReadOnly!2026';
CREATE USER 'copilot_beta'@'127.0.0.1' IDENTIFIED BY 'BetaReadOnly!2026';
GRANT SELECT ON shivaizer_tenant_beta.* TO 'copilot_beta'@'localhost', 'copilot_beta'@'127.0.0.1';

FLUSH PRIVILEGES;
