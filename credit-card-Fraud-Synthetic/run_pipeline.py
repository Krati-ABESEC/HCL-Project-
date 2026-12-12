import os
import re
import sqlite3
import pandas as pd

DB_PATH = "fraud_warehouse.db"
SCHEMA_PATH = "schema.sql"
QUERIES_PATH = "queries.sql"
CLEAN_DIR = "data_clean"
OUTPUT_DIR = "query_results"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# 1. Recreate fresh SQLite database from schema.sql
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON;")

with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
    conn.executescript(f.read())

# 2. Load cleaned CSVs
customers_df = pd.read_csv(os.path.join(CLEAN_DIR, "customers.csv"))
merchants_df = pd.read_csv(os.path.join(CLEAN_DIR, "merchants.csv"))
transactions_df = pd.read_csv(os.path.join(CLEAN_DIR, "transactions.csv"))

def align_to_table(df: pd.DataFrame, table_name: str, connection: sqlite3.Connection) -> pd.DataFrame:
    """Keeps only columns that exist in the target SQLite table and fills missing defaults."""
    cursor = connection.execute(f"PRAGMA table_info({table_name});")
    table_cols = [row[1] for row in cursor.fetchall()]
    aligned = pd.DataFrame()
    for col in table_cols:
        if col in df.columns:
            aligned[col] = df[col]
        else:
            aligned[col] = "Unknown" if "id" not in col and "amount" not in col and "is_" not in col else 0
    return aligned[table_cols]

# Prepare dim_customer
dim_customer = align_to_table(customers_df, "dim_customer", conn)
if "gender" in dim_customer.columns:
    dim_customer["gender"] = dim_customer["gender"].where(
        dim_customer["gender"].isin(["M", "F", "Other", "Unknown"]), "Unknown"
    )
if "age" in dim_customer.columns:
    dim_customer["age"] = pd.to_numeric(dim_customer["age"], errors="coerce").fillna(30).clip(18, 120).astype(int)
if "credit_limit" in dim_customer.columns:
    dim_customer["credit_limit"] = pd.to_numeric(dim_customer["credit_limit"], errors="coerce").fillna(0).clip(lower=0)

# Prepare dim_merchant
dim_merchant = align_to_table(merchants_df, "dim_merchant", conn)
if "risk_level" in dim_merchant.columns:
    dim_merchant["risk_level"] = dim_merchant["risk_level"].where(
        dim_merchant["risk_level"].isin(["Low", "Medium", "High", "Unknown"]), "Unknown"
    )

# Prepare dim_date from transaction timestamps
ts_col = next((c for c in transactions_df.columns if any(k in c.lower() for k in ["time", "date"])), None)
parsed_ts = pd.to_datetime(transactions_df[ts_col], errors="coerce").fillna(pd.Timestamp("2026-01-01 00:00:00"))
transactions_df["transaction_timestamp"] = parsed_ts.dt.strftime("%Y-%m-%d %H:%M:%S")
transactions_df["date_key"] = parsed_ts.dt.strftime("%Y%m%d").astype(int)

unique_dates = pd.DataFrame({"full_dt": parsed_ts.dt.normalize().unique()}).sort_values("full_dt")
dim_date = pd.DataFrame({
    "date_key": unique_dates["full_dt"].dt.strftime("%Y%m%d").astype(int),
    "full_date": unique_dates["full_dt"].dt.strftime("%Y-%m-%d"),
    "day_of_week": unique_dates["full_dt"].dt.dayofweek + 1,  # 1=Mon .. 7=Sun
    "day_name": unique_dates["full_dt"].dt.day_name(),
    "month_num": unique_dates["full_dt"].dt.month,
    "month_name": unique_dates["full_dt"].dt.month_name(),
    "quarter": unique_dates["full_dt"].dt.quarter,
    "year_num": unique_dates["full_dt"].dt.year,
    "is_weekend": (unique_dates["full_dt"].dt.dayofweek >= 5).astype(int),
})

# Filter or map orphan foreign keys so FK constraints succeed cleanly
valid_tx = transactions_df.copy()
if "is_valid_customer_ref" in valid_tx.columns:
    valid_tx["is_valid_customer_ref"] = valid_tx["is_valid_customer_ref"].astype(int)
    valid_tx = valid_tx[valid_tx["customer_id"].isin(dim_customer["customer_id"])]
if "is_valid_merchant_ref" in valid_tx.columns:
    valid_tx["is_valid_merchant_ref"] = valid_tx["is_valid_merchant_ref"].astype(int)
    valid_tx = valid_tx[valid_tx["merchant_id"].isin(dim_merchant["merchant_id"])]

fact_transactions = align_to_table(valid_tx, "fact_transactions", conn)
for flag_col in ["is_fraud", "is_valid_customer_ref", "is_valid_merchant_ref"]:
    if flag_col in fact_transactions.columns:
        fact_transactions[flag_col] = pd.to_numeric(fact_transactions[flag_col], errors="coerce").fillna(0).astype(int)

# 3. Insert dimensions first, then fact table
dim_customer.to_sql("dim_customer", conn, if_exists="append", index=False)
dim_merchant.to_sql("dim_merchant", conn, if_exists="append", index=False)
dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
fact_transactions.to_sql("fact_transactions", conn, if_exists="append", index=False)
conn.commit()
print(f"Loaded {len(fact_transactions)} transactions into {DB_PATH}.")

# 4. Parse and run every query in queries.sql, saving each result to CSV
with open(QUERIES_PATH, "r", encoding="utf-8") as f:
    sql_text = f.read()

# Split queries by semicolon while extracting optional "-- name: query_name" tags
raw_statements = [s.strip() for s in sql_text.split(";") if s.strip()]

for idx, stmt in enumerate(raw_statements, start=1):
    # Skip comment-only blocks
    non_comment_lines = [line for line in stmt.splitlines() if not line.strip().startswith("--")]
    if not "".join(non_comment_lines).strip():
        continue

    match = re.search(r"--\s*name:\s*([A-Za-z0-9_]+)", stmt)
    query_name = match.group(1) if match else f"query_{idx}"

    result_df = pd.read_sql_query(stmt, conn)
    out_file = os.path.join(OUTPUT_DIR, f"{query_name}.csv")
    result_df.to_csv(out_file, index=False)
    print(f"Saved {out_file} ({len(result_df)} rows)")

conn.close()