-- ==============================================================================
-- Shivaizer ERP AI Copilot - Multi-Tenant Seed Data
-- Tenants:
--   1. tenant_alpha -> Apex Precision Manufacturing Pvt Ltd (Noida / Delhi NCR)
--   2. tenant_beta  -> Horizon Electro-Retail Distributors Ltd (Mumbai)
-- Demo Passwords:
--   Tenant Alpha users: Alpha@2026
--   Tenant Beta users:  Beta@2026
-- ==============================================================================

-- ==============================================================================
-- 1. Control Database Seed (Tenants & Multi-Role Users)
-- ==============================================================================
USE shivaizer_control;

INSERT INTO tenants (tenant_id, tenant_name, db_name, industry, headquarters_city) VALUES
('tenant_alpha', 'Apex Precision Manufacturing Pvt Ltd', 'shivaizer_tenant_alpha', 'Industrial Hydraulics & CNC', 'Noida, Uttar Pradesh'),
('tenant_beta', 'Horizon Electro-Retail Distributors Ltd', 'shivaizer_tenant_beta', 'Solar & Power Electronics', 'Mumbai, Maharashtra');

-- BCrypt hashes:
-- Alpha@2026 -> $2b$10$dVefOKhg/rXm7cSu.5TLoOdVADTmWPoIHs.Bifp0HWgmLWflj7ULy
-- Beta@2026  -> $2b$10$jnBRHFJiCLnLfNOP0KEDtOnC.6.uEw/JTHZGwuE.uEm9Y3H51x/di
INSERT INTO users (tenant_id, username, email, full_name, password_hash, role) VALUES
('tenant_alpha', 'alpha_admin',    'admin@apexmfg.in',    'Rohan Sharma (Alpha Admin)',       '$2b$10$dVefOKhg/rXm7cSu.5TLoOdVADTmWPoIHs.Bifp0HWgmLWflj7ULy', 'ADMIN'),
('tenant_alpha', 'alpha_sales',    'sales@apexmfg.in',    'Priya Verma (Alpha Sales Lead)',   '$2b$10$dVefOKhg/rXm7cSu.5TLoOdVADTmWPoIHs.Bifp0HWgmLWflj7ULy', 'SALES'),
('tenant_alpha', 'alpha_purchase', 'purchase@apexmfg.in', 'Amit Chauhan (Alpha Procurement)', '$2b$10$dVefOKhg/rXm7cSu.5TLoOdVADTmWPoIHs.Bifp0HWgmLWflj7ULy', 'PURCHASE'),
('tenant_alpha', 'alpha_viewer',   'viewer@apexmfg.in',   'Neha Gupta (Alpha Auditor)',       '$2b$10$dVefOKhg/rXm7cSu.5TLoOdVADTmWPoIHs.Bifp0HWgmLWflj7ULy', 'VIEWER'),
('tenant_beta',  'beta_admin',     'admin@horizonelec.in',    'Vikram Nair (Beta Admin)',      '$2b$10$jnBRHFJiCLnLfNOP0KEDtOnC.6.uEw/JTHZGwuE.uEm9Y3H51x/di', 'ADMIN'),
('tenant_beta',  'beta_sales',     'sales@horizonelec.in',    'Ananya Iyer (Beta Sales)',      '$2b$10$jnBRHFJiCLnLfNOP0KEDtOnC.6.uEw/JTHZGwuE.uEm9Y3H51x/di', 'SALES'),
('tenant_beta',  'beta_purchase',  'purchase@horizonelec.in', 'Siddharth Rao (Beta Purchase)', '$2b$10$jnBRHFJiCLnLfNOP0KEDtOnC.6.uEw/JTHZGwuE.uEm9Y3H51x/di', 'PURCHASE'),
('tenant_beta',  'beta_viewer',    'viewer@horizonelec.in',   'Meera Kulkarni (Beta Viewer)',  '$2b$10$jnBRHFJiCLnLfNOP0KEDtOnC.6.uEw/JTHZGwuE.uEm9Y3H51x/di', 'VIEWER');

-- ==============================================================================
-- 2. Tenant Alpha ERP Seed (shivaizer_tenant_alpha)
-- ==============================================================================
USE shivaizer_tenant_alpha;

INSERT INTO items (item_id, sku, item_name, category, item_type, uom, unit_cost, selling_price, reorder_level, safety_stock, lead_time_days) VALUES
(1,  'FG-HPX1',     'Hydraulic Pump X1',              'Hydraulics',    'FINISHED_GOOD', 'PCS', 14200.00, 22500.00, 20, 10, 10),
(2,  'FG-PVV2',     'Precision Valve Assembly V2',    'Valves',        'FINISHED_GOOD', 'PCS',  6400.00, 10800.00, 30, 15,  7),
(3,  'FG-CNC3',     'CNC Spindle Module S3',          'CNC Systems',   'FINISHED_GOOD', 'PCS', 21000.00, 33000.00, 12,  6, 14),
(4,  'RM-BRG-6205', 'Steel Ball Bearing 6205',        'Bearings',      'COMPONENT',     'PCS',   420.00,   650.00, 120, 50, 10),
(5,  'RM-SEAL-VIT', 'Viton High-Pressure Seal Kit',   'Seals',         'COMPONENT',     'KIT',   280.00,   450.00, 100, 40, 14),
(6,  'RM-HSG-CI',   'Cast Iron Pump Housing',         'Castings',      'RAW_MATERIAL',  'PCS',  3900.00,     0.00, 35, 15, 12),
(7,  'RM-SFT-SS',   'Stainless Steel Drive Shaft',    'Machined Parts','COMPONENT',     'PCS',  1850.00,     0.00, 40, 20,  8),
(8,  'RM-COP-COIL', 'Copper Solenoid Coil 24V',       'Electrical',    'COMPONENT',     'PCS',  1150.00,     0.00, 60, 25,  9),
(9,  'RM-FLT-HYD',  'Hydraulic Micron Filter 10u',    'Filtration',    'COMPONENT',     'PCS',   590.00,     0.00, 80, 30,  6),
(10, 'RM-BOLT-M12', 'High-Tensile Flange Bolt M12',   'Fasteners',     'RAW_MATERIAL',  'PCS',    35.00,     0.00, 500, 200, 4);

-- Deliberate stockout scenarios: RM-SEAL-VIT (CRITICAL), RM-BRG-6205 (HIGH), RM-FLT-HYD (MEDIUM)
INSERT INTO inventory (item_id, warehouse_code, warehouse_city, quantity_on_hand, reserved_qty, last_restocked_at) VALUES
(1,  'WH-NOIDA-01', 'Noida', 42,  8, '2026-11-22'),
(2,  'WH-NOIDA-01', 'Noida', 58, 10, '2026-11-25'),
(3,  'WH-NOIDA-01', 'Noida', 18,  4, '2026-11-18'),
(4,  'WH-NOIDA-01', 'Noida', 78, 18, '2026-11-10'),
(5,  'WH-NOIDA-01', 'Noida', 32, 12, '2026-11-05'),
(6,  'WH-NOIDA-01', 'Noida', 64, 10, '2026-11-28'),
(7,  'WH-NOIDA-01', 'Noida', 52, 12, '2026-11-20'),
(8,  'WH-NOIDA-01', 'Noida', 95, 15, '2026-11-26'),
(9,  'WH-NOIDA-01', 'Noida', 62, 14, '2026-11-15'),
(10, 'WH-NOIDA-01', 'Noida', 2400, 300, '2026-12-01');

INSERT INTO boms (bom_id, finished_item_id, bom_code, version, notes) VALUES
(1, 1, 'BOM-HPX1-2026', 'v2.1', 'Standard assembly BOM for Hydraulic Pump X1'),
(2, 2, 'BOM-PVV2-2026', 'v1.4', 'Standard assembly BOM for Precision Valve Assembly V2'),
(3, 3, 'BOM-CNC3-2026', 'v1.0', 'High-RPM CNC Spindle Module S3 assembly');

INSERT INTO bom_items (bom_id, component_item_id, qty_per_unit, scrap_factor_pct) VALUES
(1, 6, 1.00, 1.50),
(1, 7, 1.00, 1.00),
(1, 4, 2.00, 2.00),
(1, 5, 4.00, 3.00),
(1, 10, 8.00, 2.50),
(2, 8, 1.00, 1.50),
(2, 5, 2.00, 2.50),
(2, 9, 1.00, 2.00),
(2, 10, 4.00, 2.00),
(3, 7, 1.00, 1.00),
(3, 4, 4.00, 2.00),
(3, 8, 2.00, 1.50),
(3, 10, 6.00, 2.00);

INSERT INTO vendors (vendor_id, vendor_code, vendor_name, city, region, state, rating, payment_terms, gstin) VALUES
(1, 'VND-A01', 'Noida Bearings & Seals Pvt Ltd',   'Noida',     'Delhi NCR',  'Uttar Pradesh', 4.85, 'Net 30', '09AABCN1234A1Z5'),
(2, 'VND-A02', 'Okhla Precision Castings',         'New Delhi', 'Delhi NCR',  'Delhi',         4.60, 'Net 45', '07AAACO5678B1Z2'),
(3, 'VND-A03', 'Gurugram Industrial Fasteners',    'Gurugram',  'Delhi NCR',  'Haryana',       4.55, 'Net 30', '06AAACG9012C1Z8'),
(4, 'VND-A04', 'Pune Hydraulics & Coils Ltd',      'Pune',      'West India', 'Maharashtra',   4.75, 'Net 30', '27AAACP3456D1Z1'),
(5, 'VND-A05', 'Faridabad Steel Alloys & Shafts',  'Faridabad', 'Delhi NCR',  'Haryana',       4.40, 'Net 15', '06AAACF7890E1Z9');

INSERT INTO vendor_items (vendor_id, item_id, quoted_unit_price, min_order_qty, lead_time_days, is_preferred, last_quoted_at) VALUES
(1, 4,  415.00,  50, 7,  TRUE,  '2026-11-15'),
(1, 5,  275.00,  40, 10, TRUE,  '2026-11-18'),
(3, 4,  438.00,  25, 5,  FALSE, '2026-11-10'),
(5, 4,  445.00,  30, 8,  FALSE, '2026-10-29'),
(2, 6, 3850.00,  10, 12, TRUE,  '2026-11-12'),
(5, 7, 1820.00,  15, 8,  TRUE,  '2026-11-20'),
(3, 10,  34.00, 200, 4,  TRUE,  '2026-11-25'),
(4, 8, 1130.00,  20, 9,  TRUE,  '2026-11-08'),
(4, 9,  580.00,  25, 6,  TRUE,  '2026-11-19'),
(1, 9,  610.00,  20, 5,  FALSE, '2026-11-21');

INSERT INTO customers (customer_id, customer_code, customer_name, segment, city, region, gstin, credit_limit) VALUES
(1, 'CUS-A01', 'Bharat Heavy Engineering Ltd',     'Enterprise', 'Noida',     'Delhi NCR',  '09AAACB1111A1Z1', 2500000.00),
(2, 'CUS-A02', 'Metro Infra Projects Noida',       'Enterprise', 'New Delhi', 'Delhi NCR',  '07AAACM2222B1Z2', 1800000.00),
(3, 'CUS-A03', 'Sahyadri Auto Ancillaries',        'Mid-Market', 'Pune',      'West India', '27AAACS3333C1Z3', 1200000.00),
(4, 'CUS-A04', 'Northern Rail Maintenance Works',  'Government', 'Lucknow',   'North India','09AAACN4444D1Z4', 3000000.00),
(5, 'CUS-A05', 'Shakti Agro Machinery Pvt Ltd',    'Mid-Market', 'Ludhiana',  'North India','03AAACS5555E1Z5',  950000.00);

-- 15 months of Sales Orders (2025-10 to 2026-12) including a Q3 festive demand spike in 2026-09
INSERT INTO sales_orders (so_id, so_number, customer_id, order_date, status, total_amount, sales_rep) VALUES
(1,  'SO-A-2510-01', 1, '2025-10-14', 'DELIVERED', 450000.00, 'Priya Verma'),
(2,  'SO-A-2511-01', 2, '2025-11-18', 'DELIVERED', 513000.00, 'Priya Verma'),
(3,  'SO-A-2512-01', 3, '2025-12-12', 'DELIVERED', 576000.00, 'Karan Malhotra'),
(4,  'SO-A-2601-01', 1, '2026-01-19', 'DELIVERED', 540000.00, 'Priya Verma'),
(5,  'SO-A-2602-01', 4, '2026-02-15', 'DELIVERED', 612000.00, 'Priya Verma'),
(6,  'SO-A-2603-01', 5, '2026-03-22', 'DELIVERED', 684000.00, 'Karan Malhotra'),
(7,  'SO-A-2604-01', 2, '2026-04-16', 'DELIVERED', 630000.00, 'Priya Verma'),
(8,  'SO-A-2605-01', 3, '2026-05-14', 'DELIVERED', 702000.00, 'Karan Malhotra'),
(9,  'SO-A-2606-01', 1, '2026-06-20', 'DELIVERED', 747000.00, 'Priya Verma'),
(10, 'SO-A-2607-01', 4, '2026-07-17', 'DELIVERED', 783000.00, 'Priya Verma'),
(11, 'SO-A-2608-01', 2, '2026-08-21', 'DELIVERED', 810000.00, 'Karan Malhotra'),
(12, 'SO-A-2609-01', 1, '2026-09-12', 'DELIVERED', 1485000.00, 'Priya Verma'),
(13, 'SO-A-2609-02', 4, '2026-09-26', 'DELIVERED', 495000.00, 'Karan Malhotra'),
(14, 'SO-A-2610-01', 3, '2026-10-18', 'DELIVERED', 855000.00, 'Priya Verma'),
(15, 'SO-A-2611-01', 5, '2026-11-11', 'DELIVERED', 693000.00, 'Priya Verma'),
(16, 'SO-A-2611-02', 1, '2026-11-27', 'SHIPPED',   315000.00, 'Karan Malhotra'),
(17, 'SO-A-2612-01', 2, '2026-12-04', 'CONFIRMED', 450000.00, 'Priya Verma');

INSERT INTO sales_order_items (so_id, item_id, quantity, unit_price, line_total) VALUES
(1,  1, 20, 22500.00,  450000.00),
(2,  1, 18, 22500.00,  405000.00), (2, 2, 10, 10800.00, 108000.00),
(3,  1, 20, 22500.00,  450000.00), (3, 4, 194, 650.00, 126000.00),
(4,  1, 24, 22500.00,  540000.00),
(5,  2, 30, 10800.00,  324000.00), (5, 3, 8, 33000.00, 264000.00), (5, 5, 53, 450.00, 24000.00),
(6,  1, 22, 22500.00,  495000.00), (6, 2, 17, 10800.00, 189000.00),
(7,  1, 28, 22500.00,  630000.00),
(8,  2, 35, 10800.00,  378000.00), (8, 3, 9, 33000.00, 297000.00), (8, 4, 41, 650.00, 27000.00),
(9,  1, 25, 22500.00,  562500.00), (9, 5, 410, 450.00, 184500.00),
(10, 1, 26, 22500.00,  585000.00), (10, 3, 6, 33000.00, 198000.00),
(11, 1, 36, 22500.00,  810000.00),
(12, 1, 44, 22500.00,  990000.00), (12, 3, 15, 33000.00, 495000.00),
(13, 2, 40, 10800.00,  432000.00), (13, 5, 140, 450.00, 63000.00),
(14, 1, 38, 22500.00,  855000.00),
(15, 2, 35, 10800.00,  378000.00), (15, 4, 300, 650.00, 195000.00), (15, 5, 266, 450.00, 120000.00),
(16, 1, 14, 22500.00,  315000.00),
(17, 1, 20, 22500.00,  450000.00);

INSERT INTO purchase_orders (po_id, po_number, vendor_id, order_date, expected_date, status, total_amount, buyer_name) VALUES
(1, 'PO-A-2607-01', 1, '2026-07-05', '2026-07-15', 'RECEIVED',   124500.00, 'Amit Chauhan'),
(2, 'PO-A-2608-01', 2, '2026-08-10', '2026-08-22', 'RECEIVED',   192500.00, 'Amit Chauhan'),
(3, 'PO-A-2609-01', 4, '2026-09-08', '2026-09-17', 'RECEIVED',   171500.00, 'Amit Chauhan'),
(4, 'PO-A-2610-01', 1, '2026-10-12', '2026-10-22', 'RECEIVED',   138000.00, 'Amit Chauhan'),
(5, 'PO-A-2611-01', 5, '2026-11-04', '2026-11-12', 'RECEIVED',   109200.00, 'Amit Chauhan'),
(6, 'PO-A-2611-02', 3, '2026-11-24', '2026-11-29', 'RECEIVED',    68000.00, 'Amit Chauhan'),
(7, 'PO-A-2612-01', 1, '2026-12-03', '2026-12-13', 'IN_TRANSIT',  82500.00, 'Amit Chauhan');

INSERT INTO purchase_order_items (po_id, item_id, quantity, unit_cost, line_total) VALUES
(1, 4, 200,  415.00,  83000.00), (1, 5, 150, 275.00, 41500.00),
(2, 6,  50, 3850.00, 192500.00),
(3, 8, 100, 1130.00, 113000.00), (3, 9, 100, 585.00, 58500.00),
(4, 4, 200,  415.00,  83000.00), (4, 5, 200, 275.00, 55000.00),
(5, 7,  60, 1820.00, 109200.00),
(6, 10, 2000, 34.00,  68000.00),
(7, 5, 300,  275.00,  82500.00);

-- ==============================================================================
-- 3. Tenant Beta ERP Seed (shivaizer_tenant_beta)
--    Distinct SKUs, customers & vendors to prove strict tenant isolation
-- ==============================================================================
USE shivaizer_tenant_beta;

INSERT INTO items (item_id, sku, item_name, category, item_type, uom, unit_cost, selling_price, reorder_level, safety_stock, lead_time_days) VALUES
(1, 'BETA-INV-5KW', 'Solar Smart Inverter 5KW',          'Inverters',    'FINISHED_GOOD', 'PCS', 28000.00, 42000.00, 15,  8, 10),
(2, 'BETA-BAT-LFP', 'Lithium LFP Battery Pack 48V',      'Energy Storage','FINISHED_GOOD','PCS', 36000.00, 54000.00, 12,  6, 14),
(3, 'BETA-BMS-PRO', 'Smart BMS Controller Board',        'Electronics',  'COMPONENT',     'PCS',  4200.00,  6800.00, 40, 20,  9),
(4, 'BETA-PNL-550', 'Monocrystalline Solar Panel 550W',  'Solar Panels', 'FINISHED_GOOD', 'PCS',  9500.00, 14200.00, 50, 20,  7),
(5, 'BETA-MOSFET',  'High-Current MOSFET Power Array',   'Semiconductors','COMPONENT',    'PCS',   950.00,     0.00, 120, 50, 12),
(6, 'BETA-CBL-DC',  'Armored DC Solar Cable (100m)',     'Cables',       'RAW_MATERIAL',  'ROLL', 3200.00,     0.00, 30, 10,  5);

INSERT INTO inventory (item_id, warehouse_code, warehouse_city, quantity_on_hand, reserved_qty, last_restocked_at) VALUES
(1, 'WH-MUM-01', 'Mumbai', 24,  4, '2026-11-20'),
(2, 'WH-MUM-01', 'Mumbai', 19,  3, '2026-11-18'),
(3, 'WH-MUM-01', 'Mumbai', 28,  8, '2026-11-08'),
(4, 'WH-MUM-01', 'Mumbai', 110, 15,'2026-11-26'),
(5, 'WH-MUM-01', 'Mumbai', 45, 15, '2026-11-03'),
(6, 'WH-MUM-01', 'Mumbai', 65,  5, '2026-11-29');

INSERT INTO boms (bom_id, finished_item_id, bom_code, version, notes) VALUES
(1, 1, 'BOM-BETA-INV5KW', 'v1.2', 'Horizon 5KW Inverter power assembly'),
(2, 2, 'BOM-BETA-BATLFP', 'v2.0', 'Horizon 48V LFP Storage module');

INSERT INTO bom_items (bom_id, component_item_id, qty_per_unit, scrap_factor_pct) VALUES
(1, 3, 1.00, 1.00),
(1, 5, 6.00, 2.50),
(1, 6, 0.25, 2.00),
(2, 3, 1.00, 1.00),
(2, 6, 0.50, 1.50);

INSERT INTO vendors (vendor_id, vendor_code, vendor_name, city, region, state, rating, payment_terms, gstin) VALUES
(1, 'VND-B01', 'Thane Power Semiconductors Pvt Ltd', 'Thane',     'West India', 'Maharashtra', 4.70, 'Net 30', '27AAACT1001B1Z4'),
(2, 'VND-B02', 'Bengaluru Cell Tech Systems',        'Bengaluru', 'South India','Karnataka',   4.85, 'Net 45', '29AAACB2002C1Z9'),
(3, 'VND-B03', 'Dwarka Solar Connectors',            'New Delhi', 'Delhi NCR',  'Delhi',       4.45, 'Net 30', '07AAACD3003D1Z1');

INSERT INTO vendor_items (vendor_id, item_id, quoted_unit_price, min_order_qty, lead_time_days, is_preferred, last_quoted_at) VALUES
(1, 5,  930.00,  50, 11, TRUE,  '2026-11-16'),
(2, 3, 4150.00,  20,  9, TRUE,  '2026-11-18'),
(3, 6, 3150.00,  10,  5, TRUE,  '2026-11-22');

INSERT INTO customers (customer_id, customer_code, customer_name, segment, city, region, gstin, credit_limit) VALUES
(1, 'CUS-B01', 'Sentinel_Beta_Customer_XYZ', 'Enterprise', 'Mumbai',    'West India',  '27AAACS9999B1Z1', 4000000.00),
(2, 'CUS-B02', 'Deccan Solar Grid Corp',     'Enterprise', 'Hyderabad', 'South India', '36AAACD8888B1Z2', 2500000.00),
(3, 'CUS-B03', 'Konkan EV Charging Hubs',    'Mid-Market', 'Pune',      'West India',  '27AAACK7777B1Z3', 1500000.00);

INSERT INTO sales_orders (so_id, so_number, customer_id, order_date, status, total_amount, sales_rep) VALUES
(1,  'SO-B-2512-01', 1, '2025-12-10', 'DELIVERED', 630000.00, 'Ananya Iyer'),
(2,  'SO-B-2601-01', 2, '2026-01-15', 'DELIVERED', 756000.00, 'Ananya Iyer'),
(3,  'SO-B-2602-01', 3, '2026-02-20', 'DELIVERED', 540000.00, 'Ananya Iyer'),
(4,  'SO-B-2603-01', 1, '2026-03-18', 'DELIVERED', 840000.00, 'Ananya Iyer'),
(5,  'SO-B-2604-01', 2, '2026-04-22', 'DELIVERED', 710000.00, 'Ritesh Deshmukh'),
(6,  'SO-B-2605-01', 1, '2026-05-19', 'DELIVERED', 960000.00, 'Ananya Iyer'),
(7,  'SO-B-2606-01', 3, '2026-06-14', 'DELIVERED', 852000.00, 'Ritesh Deshmukh'),
(8,  'SO-B-2607-01', 2, '2026-07-23', 'DELIVERED', 918000.00, 'Ananya Iyer'),
(9,  'SO-B-2608-01', 1, '2026-08-18', 'DELIVERED', 1020000.00,'Ananya Iyer'),
(10, 'SO-B-2609-01', 2, '2026-09-25', 'DELIVERED', 1152000.00,'Ananya Iyer'),
(11, 'SO-B-2610-01', 3, '2026-10-16', 'DELIVERED', 1080000.00,'Ritesh Deshmukh'),
(12, 'SO-B-2611-01', 1, '2026-11-24', 'DELIVERED', 1296000.00,'Ananya Iyer'),
(13, 'SO-B-2612-01', 2, '2026-12-05', 'CONFIRMED',  840000.00,'Ananya Iyer');

INSERT INTO sales_order_items (so_id, item_id, quantity, unit_price, line_total) VALUES
(1,  1, 15, 42000.00,  630000.00),
(2,  2, 14, 54000.00,  756000.00),
(3,  2, 10, 54000.00,  540000.00),
(4,  1, 20, 42000.00,  840000.00),
(5,  4, 50, 14200.00,  710000.00),
(6,  1, 10, 42000.00,  420000.00), (6, 2, 10, 54000.00, 540000.00),
(7,  4, 60, 14200.00,  852000.00),
(8,  2, 17, 54000.00,  918000.00),
(9,  1, 15, 42000.00,  630000.00), (9, 3, 57, 6800.00, 390000.00),
(10, 2, 16, 54000.00,  864000.00), (10, 4, 20, 14200.00, 288000.00),
(11, 2, 20, 54000.00, 1080000.00),
(12, 2, 24, 54000.00, 1296000.00),
(13, 1, 20, 42000.00,  840000.00);

INSERT INTO purchase_orders (po_id, po_number, vendor_id, order_date, expected_date, status, total_amount, buyer_name) VALUES
(1, 'PO-B-2609-01', 1, '2026-09-10', '2026-09-21', 'RECEIVED',   186000.00, 'Siddharth Rao'),
(2, 'PO-B-2610-01', 2, '2026-10-14', '2026-10-23', 'RECEIVED',   249000.00, 'Siddharth Rao'),
(3, 'PO-B-2611-01', 3, '2026-11-18', '2026-11-23', 'RECEIVED',    94500.00, 'Siddharth Rao'),
(4, 'PO-B-2612-01', 1, '2026-12-02', '2026-12-13', 'IN_TRANSIT', 139500.00, 'Siddharth Rao');

INSERT INTO purchase_order_items (po_id, item_id, quantity, unit_cost, line_total) VALUES
(1, 5, 200,  930.00, 186000.00),
(2, 3,  60, 4150.00, 249000.00),
(3, 6,  30, 3150.00,  94500.00),
(4, 5, 150,  930.00, 139500.00);
