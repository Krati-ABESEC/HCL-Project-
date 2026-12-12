PRAGMA foreign_keys = ON;

-- 1. Customer Dimension
CREATE TABLE dim_customer (
    customer_id      TEXT PRIMARY KEY,
    full_name        TEXT NOT NULL DEFAULT 'Unknown',
    gender           TEXT CHECK (gender IN ('M', 'F', 'Other', 'Unknown')),
    age              INTEGER CHECK (age >= 18 AND age <= 120),
    city             TEXT NOT NULL DEFAULT 'Unknown',
    state            TEXT NOT NULL DEFAULT 'Unknown',
    credit_limit     REAL NOT NULL CHECK (credit_limit >= 0)
);

-- 2. Merchant Dimension
CREATE TABLE dim_merchant (
    merchant_id      TEXT PRIMARY KEY,
    merchant_name    TEXT NOT NULL DEFAULT 'Unknown',
    category         TEXT NOT NULL DEFAULT 'Unknown',
    city             TEXT NOT NULL DEFAULT 'Unknown',
    country          TEXT NOT NULL DEFAULT 'Unknown',
    risk_level       TEXT DEFAULT 'Low' CHECK (risk_level IN ('Low', 'Medium', 'High', 'Unknown'))
);

-- 3. Date Dimension
CREATE TABLE dim_date (
    date_key         INTEGER PRIMARY KEY CHECK (date_key BETWEEN 19000101 AND 29991231),
    full_date        TEXT NOT NULL UNIQUE, -- ISO format: YYYY-MM-DD
    day_of_week      INTEGER NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name         TEXT NOT NULL,
    month_num        INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name       TEXT NOT NULL,
    quarter          INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year_num         INTEGER NOT NULL CHECK (year_num >= 1900),
    is_weekend       INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

-- 4. Central Transactions Fact Table
CREATE TABLE fact_transactions (
    transaction_id         TEXT PRIMARY KEY,
    customer_id            TEXT NOT NULL,
    merchant_id            TEXT NOT NULL,
    date_key               INTEGER NOT NULL,
    transaction_timestamp  TEXT NOT NULL, -- ISO format: YYYY-MM-DD HH:MM:SS
    amount                 REAL NOT NULL CHECK (amount >= 0),
    payment_channel        TEXT DEFAULT 'Unknown',
    is_fraud               INTEGER NOT NULL DEFAULT 0 CHECK (is_fraud IN (0, 1)),
    is_valid_customer_ref  INTEGER NOT NULL DEFAULT 1 CHECK (is_valid_customer_ref IN (0, 1)),
    is_valid_merchant_ref  INTEGER NOT NULL DEFAULT 1 CHECK (is_valid_merchant_ref IN (0, 1)),

    CONSTRAINT fk_tx_customer FOREIGN KEY (customer_id)
        REFERENCES dim_customer (customer_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,

    CONSTRAINT fk_tx_merchant FOREIGN KEY (merchant_id)
        REFERENCES dim_merchant (merchant_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,

    CONSTRAINT fk_tx_date FOREIGN KEY (date_key)
        REFERENCES dim_date (date_key)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- Recommended indexes on Foreign Keys for fast star-join queries
CREATE INDEX idx_fact_tx_customer ON fact_transactions(customer_id);
CREATE INDEX idx_fact_tx_merchant ON fact_transactions(merchant_id);
CREATE INDEX idx_fact_tx_date     ON fact_transactions(date_key);