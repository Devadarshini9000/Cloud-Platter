-- =====================================================================
-- Cloud Platter: Cloud Kitchen Management System
-- DBMS Course Project Relational Database Schema (DDL) for SQLite3
-- =====================================================================

-- 1. User Profiles Table (Stores User Information: Phone, Address, 2 Roles)
CREATE TABLE IF NOT EXISTS kitchen_userprofile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('customer', 'admin')),
    phone VARCHAR(15),
    address TEXT,
    avatar VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES auth_user(id) ON DELETE CASCADE
);

-- 2. Food Categories Table
CREATE TABLE IF NOT EXISTS kitchen_category (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Menu Items Table (Cloud Kitchen Food Items with Cost & Availability Status)
CREATE TABLE IF NOT EXISTS kitchen_menuitem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(8, 2) NOT NULL CHECK (price >= 0),
    is_veg BOOLEAN DEFAULT 1,
    preparation_time INTEGER DEFAULT 15 CHECK (preparation_time > 0),
    image VARCHAR(100),
    is_available BOOLEAN DEFAULT 1, -- 1: Available / In Stock, 0: Over / Out of Stock
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES kitchen_category(id) ON DELETE CASCADE
);

-- 4. Customer Orders Table (Stores Delivery Address, Cost Breakdown & Payment Method)
CREATE TABLE IF NOT EXISTS kitchen_order (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    order_number VARCHAR(32) UNIQUE NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    customer_phone VARCHAR(15) NOT NULL,
    delivery_address TEXT NOT NULL,
    special_instructions TEXT,
    subtotal DECIMAL(10, 2) DEFAULT 0.00,
    tax_amount DECIMAL(10, 2) DEFAULT 0.00, -- 5% Tax / GST
    delivery_fee DECIMAL(10, 2) DEFAULT 0.00, -- Cloud delivery charge
    total_amount DECIMAL(10, 2) DEFAULT 0.00,
    payment_method VARCHAR(20) NOT NULL CHECK (payment_method IN ('COD', 'UPI', 'CARD', 'NETBANKING')),
    payment_status VARCHAR(20) DEFAULT 'PENDING',
    status VARCHAR(20) NOT NULL CHECK (status IN ('PENDING', 'PREPARING', 'READY', 'DELIVERED', 'CANCELLED')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES auth_user(id) ON DELETE CASCADE
);

-- 5. Order Items Table (Relational Line Items)
CREATE TABLE IF NOT EXISTS kitchen_orderitem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    menu_item_id INTEGER,
    item_name VARCHAR(100) NOT NULL,
    price DECIMAL(8, 2) NOT NULL,
    quantity INTEGER DEFAULT 1 CHECK (quantity > 0),
    subtotal DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES kitchen_order(id) ON DELETE CASCADE,
    FOREIGN KEY (menu_item_id) REFERENCES kitchen_menuitem(id) ON DELETE SET NULL
);

-- 6. Kitchen Documents & Files Table (Manage Files CRUD)
CREATE TABLE IF NOT EXISTS kitchen_kitchenfile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uploaded_by_id INTEGER NOT NULL,
    title VARCHAR(150) NOT NULL,
    file_type VARCHAR(30) NOT NULL CHECK (file_type IN ('audit', 'invoice', 'menu', 'report', 'other')),
    file VARCHAR(100) NOT NULL,
    description TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (uploaded_by_id) REFERENCES auth_user(id) ON DELETE CASCADE
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_order_customer ON kitchen_order(customer_id);
CREATE INDEX IF NOT EXISTS idx_order_status ON kitchen_order(status);
CREATE INDEX IF NOT EXISTS idx_menuitem_category ON kitchen_menuitem(category_id);
CREATE INDEX IF NOT EXISTS idx_orderitem_order ON kitchen_orderitem(order_id);
