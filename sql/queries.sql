-- =====================================================================
-- Cloud Platter: Cloud Kitchen Management System
-- DBMS Course Project Sample SQL Queries (DML & DQL) for SQLite3
-- =====================================================================

-- -------------------------------------------------------------
-- 1. USER INFORMATION QUERIES (DBMS Requirement)
-- -------------------------------------------------------------

-- Fetch complete user profile data with 2 roles (Customer / Admin)
SELECT 
    u.id AS user_id,
    u.username,
    u.email,
    u.first_name || ' ' || u.last_name AS full_name,
    p.role,
    p.phone,
    p.address,
    p.avatar,
    p.created_at AS registered_date
FROM auth_user u
JOIN kitchen_userprofile p ON u.id = p.user_id
ORDER BY p.created_at DESC;

-- Filter by role: All Customer accounts stored in database
SELECT 
    u.username,
    u.email,
    p.phone,
    p.address AS default_delivery_address
FROM auth_user u
JOIN kitchen_userprofile p ON u.id = p.user_id
WHERE p.role = 'customer';


-- -------------------------------------------------------------
-- 2. USER DETAILS WITH THEIR ORDER HISTORY (Admin Requirement)
-- -------------------------------------------------------------

-- Query each customer with aggregate order count and total spending
SELECT 
    u.id AS user_id,
    u.username,
    u.email,
    p.phone,
    p.address,
    COUNT(o.id) AS total_orders_placed,
    COALESCE(SUM(o.total_amount), 0.00) AS total_amount_spent
FROM auth_user u
JOIN kitchen_userprofile p ON u.id = p.user_id
LEFT JOIN kitchen_order o ON u.id = o.customer_id
WHERE p.role = 'customer'
GROUP BY u.id, u.username, u.email, p.phone, p.address
ORDER BY total_amount_spent DESC;

-- Detailed order history for a specific customer (e.g. customer_maya)
SELECT 
    o.order_number,
    o.customer_name,
    o.delivery_address,
    o.payment_method,
    o.subtotal,
    o.tax_amount,
    o.delivery_fee,
    o.total_amount,
    o.status,
    o.created_at
FROM kitchen_order o
JOIN auth_user u ON o.customer_id = u.id
WHERE u.username = 'customer_maya'
ORDER BY o.created_at DESC;


-- -------------------------------------------------------------
-- 3. FOOD ITEMS & AVAILABILITY (CRUD & Out-of-Stock)
-- -------------------------------------------------------------

-- List all food items showing whether available or over (out of stock)
SELECT 
    m.id,
    m.name AS dish_name,
    c.name AS category_name,
    m.price,
    m.is_veg,
    CASE 
        WHEN m.is_available = 1 THEN 'Available / In Stock'
        ELSE 'Over / Out of Stock'
    END AS stock_status
FROM kitchen_menuitem m
JOIN kitchen_category c ON m.category_id = c.id
ORDER BY c.name, m.name;


-- -------------------------------------------------------------
-- 4. FINANCIAL BREAKDOWN & AGGREGATIONS (Tax, Delivery, Revenue)
-- -------------------------------------------------------------

-- Total revenue, tax collected, and delivery charges breakdown
SELECT 
    COUNT(id) AS total_orders,
    SUM(subtotal) AS gross_sales_subtotal,
    SUM(tax_amount) AS total_tax_collected,
    SUM(delivery_fee) AS total_delivery_charges,
    SUM(total_amount) AS net_revenue
FROM kitchen_order
WHERE status = 'DELIVERED';

-- Orders grouped by Payment Method (COD vs UPI vs CARD)
SELECT 
    payment_method,
    COUNT(id) AS order_count,
    SUM(total_amount) AS total_revenue_by_method
FROM kitchen_order
GROUP BY payment_method
ORDER BY total_revenue_by_method DESC;


-- -------------------------------------------------------------
-- 5. RELATIONAL ORDER JOIN WITH LINE ITEMS
-- -------------------------------------------------------------

-- Retrieve all orders with customer details and each item ordered
SELECT 
    o.order_number,
    o.customer_name,
    oi.item_name,
    oi.quantity,
    oi.price AS unit_price,
    oi.subtotal AS item_subtotal,
    o.payment_method,
    o.total_amount AS order_grand_total,
    o.status
FROM kitchen_order o
JOIN kitchen_orderitem oi ON o.id = oi.order_id
ORDER BY o.created_at DESC;
