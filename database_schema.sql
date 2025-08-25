-- Llanero Library Management App Database Schema
-- SQLite compatible schema with future PostgreSQL migration support

-- Configuration table for app settings
CREATE TABLE config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key_name VARCHAR(50) UNIQUE NOT NULL,
    value TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default configuration values
INSERT INTO config (key_name, value, description) VALUES
('hourly_rate', '5.00', 'Rate per hour in local currency'),
('weekly_subscription_price', '25.00', 'Weekly subscription price'),
('monthly_subscription_price', '90.00', 'Monthly subscription price'),
('currency_symbol', '$', 'Currency symbol for display'),
('library_name', 'Llanero Library', 'Name of the library'),
('tax_rate', '0.00', 'Tax rate as decimal (0.15 = 15%)');

-- Customers/Clients table
CREATE TABLE customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name VARCHAR(100) NOT NULL,
    mobile_number VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(100),
    subscription_type VARCHAR(20) CHECK (subscription_type IN ('none', 'weekly', 'monthly')),
    subscription_start_date DATE,
    subscription_end_date DATE,
    subscription_status VARCHAR(20) DEFAULT 'inactive' CHECK (subscription_status IN ('active', 'inactive', 'expired')),
    total_spent DECIMAL(10,2) DEFAULT 0.00,
    total_hours DECIMAL(8,2) DEFAULT 0.00,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Customer sessions (check-in/check-out tracking)
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    check_in_time TIMESTAMP NOT NULL,
    check_out_time TIMESTAMP,
    total_hours DECIMAL(8,2),
    hourly_rate DECIMAL(8,2),
    time_charge DECIMAL(10,2) DEFAULT 0.00,
    subscription_active BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
);

-- Product categories for organization
CREATE TABLE categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default categories
INSERT INTO categories (name, description) VALUES
('Beverages', 'Drinks and beverages'),
('Snacks', 'Food items and snacks'),
('Supplies', 'Library supplies and materials'),
('Services', 'Additional services');

-- Products/Items for sale (snacks, beverages, etc.)
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    category_id INTEGER,
    price DECIMAL(8,2) NOT NULL,
    cost_price DECIMAL(8,2) DEFAULT 0.00,
    current_stock INTEGER DEFAULT 0,
    min_stock_alert INTEGER DEFAULT 5,
    expiry_date DATE,
    expiry_alert_days INTEGER DEFAULT 7, -- Alert X days before expiry
    is_active BOOLEAN DEFAULT TRUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
);

-- Customer orders/purchases
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    session_id INTEGER,
    total_amount DECIMAL(10,2) NOT NULL,
    tax_amount DECIMAL(10,2) DEFAULT 0.00,
    payment_status VARCHAR(20) DEFAULT 'pending' CHECK (payment_status IN ('pending', 'paid', 'refunded')),
    payment_method VARCHAR(20) DEFAULT 'cash' CHECK (payment_method IN ('cash', 'card', 'digital', 'account')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE SET NULL
);

-- Order items (individual products in an order)
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    unit_price DECIMAL(8,2) NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
);

-- Business expenses tracking
CREATE TABLE expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount DECIMAL(10,2) NOT NULL,
    expense_date DATE NOT NULL,
    category VARCHAR(50),
    reason TEXT NOT NULL,
    receipt_reference VARCHAR(100),
    vendor VARCHAR(100),
    payment_method VARCHAR(20) DEFAULT 'cash',
    is_recurring BOOLEAN DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Stock movements for inventory tracking
CREATE TABLE stock_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    movement_type VARCHAR(20) NOT NULL CHECK (movement_type IN ('in', 'out', 'adjustment', 'expired')),
    quantity INTEGER NOT NULL,
    previous_stock INTEGER NOT NULL,
    new_stock INTEGER NOT NULL,
    reference_id INTEGER, -- Order ID or other reference
    reference_type VARCHAR(20), -- 'order', 'manual', 'expired', etc.
    reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

-- Subscription payments tracking
CREATE TABLE subscription_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    subscription_type VARCHAR(20) NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    payment_status VARCHAR(20) DEFAULT 'paid' CHECK (payment_status IN ('paid', 'pending', 'failed', 'refunded')),
    payment_method VARCHAR(20) DEFAULT 'cash',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
);

-- Activity log for audit trail
CREATE TABLE activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name VARCHAR(50) NOT NULL,
    record_id INTEGER NOT NULL,
    action VARCHAR(20) NOT NULL CHECK (action IN ('create', 'update', 'delete')),
    old_values TEXT, -- JSON string of old values
    new_values TEXT, -- JSON string of new values
    user_info TEXT, -- Could store IP, user agent, etc.
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_customers_mobile ON customers(mobile_number);
CREATE INDEX idx_customers_subscription ON customers(subscription_status, subscription_end_date);
CREATE INDEX idx_sessions_customer ON sessions(customer_id);
CREATE INDEX idx_sessions_date ON sessions(check_in_time);
CREATE INDEX idx_sessions_status ON sessions(status);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_date ON orders(created_at);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_expenses_date ON expenses(expense_date);
CREATE INDEX idx_stock_movements_product ON stock_movements(product_id);
CREATE INDEX idx_stock_movements_date ON stock_movements(created_at);
CREATE INDEX idx_subscription_payments_customer ON subscription_payments(customer_id);
CREATE INDEX idx_activity_log_table_record ON activity_log(table_name, record_id);

-- Views for common queries
CREATE VIEW active_sessions AS
SELECT 
    s.id,
    s.customer_id,
    c.full_name,
    c.mobile_number,
    s.check_in_time,
    s.subscription_active,
    ROUND((julianday('now') - julianday(s.check_in_time)) * 24, 2) as current_hours
FROM sessions s
JOIN customers c ON s.customer_id = c.id
WHERE s.status = 'active' AND s.check_out_time IS NULL;

CREATE VIEW customer_summary AS
SELECT 
    c.id,
    c.full_name,
    c.mobile_number,
    c.subscription_status,
    c.subscription_end_date,
    c.total_spent,
    c.total_hours,
    COUNT(DISTINCT s.id) as total_sessions,
    COUNT(DISTINCT o.id) as total_orders,
    COALESCE(MAX(s.check_in_time), c.created_at) as last_visit
FROM customers c
LEFT JOIN sessions s ON c.id = s.customer_id
LEFT JOIN orders o ON c.id = o.customer_id
GROUP BY c.id;

CREATE VIEW low_stock_items AS
SELECT 
    p.id,
    p.name,
    p.current_stock,
    p.min_stock_alert,
    c.name as category_name
FROM products p
LEFT JOIN categories c ON p.category_id = c.id
WHERE p.current_stock <= p.min_stock_alert AND p.is_active = TRUE;

CREATE VIEW expiring_items AS
SELECT 
    p.id,
    p.name,
    p.expiry_date,
    p.current_stock,
    c.name as category_name,
    (julianday(p.expiry_date) - julianday('now')) as days_until_expiry
FROM products p
LEFT JOIN categories c ON p.category_id = c.id
WHERE p.expiry_date IS NOT NULL 
AND julianday(p.expiry_date) - julianday('now') <= p.expiry_alert_days
AND p.current_stock > 0
AND p.is_active = TRUE;

-- Triggers for automatic updates
CREATE TRIGGER update_customer_totals
AFTER INSERT ON orders
BEGIN
    UPDATE customers 
    SET total_spent = total_spent + NEW.total_amount,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.customer_id;
END;

CREATE TRIGGER update_product_stock
AFTER INSERT ON order_items
BEGIN
    UPDATE products 
    SET current_stock = current_stock - NEW.quantity,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.product_id;
    
    INSERT INTO stock_movements (product_id, movement_type, quantity, previous_stock, new_stock, reference_id, reference_type)
    SELECT 
        NEW.product_id,
        'out',
        NEW.quantity,
        current_stock + NEW.quantity,
        current_stock,
        NEW.order_id,
        'order'
    FROM products WHERE id = NEW.product_id;
END;

CREATE TRIGGER calculate_session_total
AFTER UPDATE OF check_out_time ON sessions
WHEN NEW.check_out_time IS NOT NULL AND OLD.check_out_time IS NULL
BEGIN
    UPDATE sessions 
    SET 
        total_hours = ROUND((julianday(NEW.check_out_time) - julianday(NEW.check_in_time)) * 24, 2),
        time_charge = CASE 
            WHEN NEW.subscription_active = TRUE THEN 0.00
            ELSE ROUND((julianday(NEW.check_out_time) - julianday(NEW.check_in_time)) * 24 * NEW.hourly_rate, 2)
        END,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.id;
    
    UPDATE customers 
    SET total_hours = total_hours + (
        SELECT total_hours FROM sessions WHERE id = NEW.id
    ),
    updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.customer_id;
END;
