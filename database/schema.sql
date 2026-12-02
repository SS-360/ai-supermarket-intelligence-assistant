-- ============================================================================
-- AI Powered Supermarket Intelligence Assistant - MySQL 8.0+ Normalized Schema
-- ============================================================================
-- Includes: Foreign keys, composite indexes, unique constraints, timestamps,
-- batch-level expiry tracking, demo vs real data separation (`data_source`),
-- audit logging, cart items, inventory movements, and ML/AI metadata tables.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS supermarket_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE supermarket_db;

-- 1. Users (Customers & Admins)
CREATE TABLE IF NOT EXISTS users (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',
  phone VARCHAR(30) NULL,
  address VARCHAR(255) NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_users_email (email),
  INDEX idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Categories
CREATE TABLE IF NOT EXISTS categories (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  slug VARCHAR(120) NOT NULL,
  description TEXT NULL,
  aisle_zone VARCHAR(50) NULL,
  image_url VARCHAR(500) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_categories_name (name),
  UNIQUE KEY uq_categories_slug (slug)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Products
CREATE TABLE IF NOT EXISTS products (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  sku VARCHAR(64) NOT NULL,
  name VARCHAR(180) NOT NULL,
  brand VARCHAR(100) NOT NULL,
  category_id BIGINT NOT NULL,
  description TEXT NULL,
  unit VARCHAR(50) NOT NULL DEFAULT '1 unit',
  price DECIMAL(10, 2) NOT NULL,
  aisle_location VARCHAR(60) NOT NULL,
  image_url VARCHAR(500) NULL,
  is_featured BOOLEAN NOT NULL DEFAULT FALSE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  popularity_score INT NOT NULL DEFAULT 0,
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_products_sku (sku),
  INDEX idx_products_name (name),
  INDEX idx_products_brand (brand),
  INDEX idx_products_category (category_id),
  INDEX idx_products_price (price),
  INDEX idx_products_source (data_source),
  CONSTRAINT fk_products_category FOREIGN KEY (category_id)
    REFERENCES categories (id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Inventory (Aggregated Non-Expired Available Quantity per Product)
CREATE TABLE IF NOT EXISTS inventory (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_id BIGINT NOT NULL,
  available_quantity INT NOT NULL DEFAULT 0,
  reserved_quantity INT NOT NULL DEFAULT 0,
  reorder_level INT NOT NULL DEFAULT 15,
  max_stock_level INT NOT NULL DEFAULT 200,
  last_restocked_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_inventory_product (product_id),
  INDEX idx_inventory_low_stock (available_quantity, reorder_level),
  CONSTRAINT fk_inventory_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Product Batches (Batch-level Stock & Expiry Tracking)
CREATE TABLE IF NOT EXISTS product_batches (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_id BIGINT NOT NULL,
  batch_number VARCHAR(80) NOT NULL,
  quantity INT NOT NULL DEFAULT 0,
  initial_quantity INT NOT NULL DEFAULT 0,
  cost_price DECIMAL(10, 2) NULL,
  manufactured_date DATE NULL,
  expiry_date DATE NOT NULL,
  is_expired BOOLEAN NOT NULL DEFAULT FALSE,
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_product_batch (product_id, batch_number),
  INDEX idx_batches_expiry (expiry_date, is_expired),
  INDEX idx_batches_product_qty (product_id, is_expired, quantity),
  CONSTRAINT fk_batches_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Inventory Movements (Full Stock Audit Trail)
CREATE TABLE IF NOT EXISTS inventory_movements (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_id BIGINT NOT NULL,
  batch_id BIGINT NULL,
  movement_type ENUM('restock', 'sale', 'adjustment', 'expired_writeoff', 'import') NOT NULL,
  quantity_change INT NOT NULL,
  quantity_after INT NOT NULL,
  reference_note VARCHAR(255) NULL,
  performed_by BIGINT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_movements_product_date (product_id, created_at),
  CONSTRAINT fk_movements_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_movements_batch FOREIGN KEY (batch_id)
    REFERENCES product_batches (id) ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT fk_movements_user FOREIGN KEY (performed_by)
    REFERENCES users (id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Offers & Discounts
CREATE TABLE IF NOT EXISTS offers (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(160) NOT NULL,
  description TEXT NULL,
  product_id BIGINT NULL,
  category_id BIGINT NULL,
  discount_type ENUM('percentage', 'flat') NOT NULL DEFAULT 'percentage',
  discount_value DECIMAL(10, 2) NOT NULL,
  min_quantity INT NOT NULL DEFAULT 1,
  start_date DATETIME NOT NULL,
  end_date DATETIME NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_offers_active_dates (is_active, start_date, end_date),
  INDEX idx_offers_product (product_id),
  INDEX idx_offers_category (category_id),
  CONSTRAINT fk_offers_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_offers_category FOREIGN KEY (category_id)
    REFERENCES categories (id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Sales Transactions
CREATE TABLE IF NOT EXISTS sales (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  transaction_code VARCHAR(80) NOT NULL,
  customer_id BIGINT NULL,
  channel VARCHAR(40) NOT NULL DEFAULT 'in_store_pos',
  total_items INT NOT NULL DEFAULT 0,
  subtotal DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
  discount_amount DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
  total_amount DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
  payment_method VARCHAR(40) NOT NULL DEFAULT 'UPI',
  sale_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_sales_tx_code (transaction_code),
  INDEX idx_sales_date (sale_date),
  INDEX idx_sales_source (data_source),
  INDEX idx_sales_customer (customer_id),
  CONSTRAINT fk_sales_customer FOREIGN KEY (customer_id)
    REFERENCES users (id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Sale Line Items
CREATE TABLE IF NOT EXISTS sale_items (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  sale_id BIGINT NOT NULL,
  product_id BIGINT NOT NULL,
  batch_id BIGINT NULL,
  quantity INT NOT NULL,
  unit_price DECIMAL(10, 2) NOT NULL,
  discount_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  line_total DECIMAL(12, 2) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_sale_items_sale (sale_id),
  INDEX idx_sale_items_product (product_id),
  CONSTRAINT fk_sale_items_sale FOREIGN KEY (sale_id)
    REFERENCES sales (id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_sale_items_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_sale_items_batch FOREIGN KEY (batch_id)
    REFERENCES product_batches (id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Alerts (Low Stock, Expiring Soon, Expired)
CREATE TABLE IF NOT EXISTS alerts (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_id BIGINT NOT NULL,
  batch_id BIGINT NULL,
  alert_type ENUM('low_stock', 'expiring_soon', 'expired') NOT NULL,
  severity ENUM('info', 'warning', 'critical') NOT NULL DEFAULT 'warning',
  message TEXT NOT NULL,
  current_value INT NULL,
  threshold_value INT NULL,
  status ENUM('active', 'resolved') NOT NULL DEFAULT 'active',
  resolved_by BIGINT NULL,
  resolved_at DATETIME NULL,
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_alerts_status_type (status, alert_type),
  INDEX idx_alerts_product (product_id),
  CONSTRAINT fk_alerts_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_alerts_batch FOREIGN KEY (batch_id)
    REFERENCES product_batches (id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_alerts_resolved_by FOREIGN KEY (resolved_by)
    REFERENCES users (id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Demand Forecasts (ML Outputs)
CREATE TABLE IF NOT EXISTS forecasts (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_id BIGINT NOT NULL,
  forecast_date DATE NOT NULL,
  predicted_quantity DECIMAL(10, 2) NOT NULL,
  lower_bound DECIMAL(10, 2) NULL,
  upper_bound DECIMAL(10, 2) NULL,
  model_name VARCHAR(80) NOT NULL,
  rmse DECIMAL(10, 4) NULL,
  mae DECIMAL(10, 4) NULL,
  mape DECIMAL(10, 4) NULL,
  is_experimental BOOLEAN NOT NULL DEFAULT FALSE,
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  generated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_forecast_product_date_model (product_id, forecast_date, model_name),
  INDEX idx_forecasts_date (forecast_date),
  CONSTRAINT fk_forecasts_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Product Recommendations (Apriori Market Basket Analysis Rules)
CREATE TABLE IF NOT EXISTS recommendations (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_id BIGINT NOT NULL,
  recommended_product_id BIGINT NOT NULL,
  support DECIMAL(8, 6) NOT NULL,
  confidence DECIMAL(8, 6) NOT NULL,
  lift DECIMAL(8, 4) NOT NULL,
  rule_source VARCHAR(60) NOT NULL DEFAULT 'apriori',
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_rec_pair (product_id, recommended_product_id, data_source),
  INDEX idx_rec_product_lift (product_id, lift),
  CONSTRAINT fk_rec_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_rec_recommended FOREIGN KEY (recommended_product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Shopping Cart Items (Customer Saved Basket)
CREATE TABLE IF NOT EXISTS cart_items (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  product_id BIGINT NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_cart_user_product (user_id, product_id),
  CONSTRAINT fk_cart_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_cart_product FOREIGN KEY (product_id)
    REFERENCES products (id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. CSV Import Audit Reports
CREATE TABLE IF NOT EXISTS import_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  import_type ENUM('products', 'sales') NOT NULL,
  filename VARCHAR(255) NOT NULL,
  uploaded_by BIGINT NULL,
  total_rows INT NOT NULL DEFAULT 0,
  inserted_rows INT NOT NULL DEFAULT 0,
  skipped_duplicates INT NOT NULL DEFAULT 0,
  invalid_rows INT NOT NULL DEFAULT 0,
  error_summary TEXT NULL,
  data_source ENUM('demo', 'real') NOT NULL DEFAULT 'real',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_imports_user FOREIGN KEY (uploaded_by)
    REFERENCES users (id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. Security & Operations Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NULL,
  action VARCHAR(100) NOT NULL,
  entity_type VARCHAR(60) NOT NULL,
  entity_id BIGINT NULL,
  details TEXT NULL,
  ip_address VARCHAR(64) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_audit_created (created_at),
  CONSTRAINT fk_audit_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. AI Assistant Conversation Logs
CREATE TABLE IF NOT EXISTS chat_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  session_id VARCHAR(100) NOT NULL,
  user_id BIGINT NULL,
  user_query TEXT NOT NULL,
  detected_intent VARCHAR(60) NOT NULL,
  retrieval_source VARCHAR(60) NOT NULL,
  llm_mode VARCHAR(60) NOT NULL,
  assistant_response TEXT NOT NULL,
  validation_passed BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_chat_session (session_id, created_at),
  CONSTRAINT fk_chat_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
