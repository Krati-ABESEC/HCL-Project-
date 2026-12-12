import os
import sqlite3
import pandas as pd
import numpy as np

CLEAN_DIR = "data_clean"
DB_PATH = "fraud_warehouse.db"
REPORTS_DIR = "reports"
RESULTS_CSV = os.path.join(REPORTS_DIR, "test_results.csv")

os.makedirs(REPORTS_DIR, exist_ok=True)

results = []

def record_test(test_id: str, category: str, description: str, passed: bool, details: str):
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {test_id} - {description}: {details}")
    results.append({
        "test_id": test_id,
        "category": category,
        "description": description,
        "status": status,
        "details": details
    })

def find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    for cand in candidates:
        for col_lower, orig_col in lower_map.items():
            if cand.lower() in col_lower:
                return orig_col
    return None

# Load cleaned CSVs
customers_path = os.path.join(CLEAN_DIR, "customers.csv")
merchants_path = os.path.join(CLEAN_DIR, "merchants.csv")
transactions_path = os.path.join(CLEAN_DIR, "transactions.csv")

customers = pd.read_csv(customers_path) if os.path.exists(customers_path) else pd.DataFrame()
merchants = pd.read_csv(merchants_path) if os.path.exists(merchants_path) else pd.DataFrame()
transactions = pd.read_csv(transactions_path) if os.path.exists(transactions_path) else pd.DataFrame()

cust_pk = find_col(customers, ["customer_id", "cust_id"])
merch_pk = find_col(merchants, ["merchant_id", "merch_id"])
tx_pk = find_col(transactions, ["transaction_id", "tx_id"])

tx_cust_fk = find_col(transactions, ["customer_id", "cust_id"])
tx_merch_fk = find_col(transactions, ["merchant_id", "merch_id"])
amt_col = find_col(transactions, ["amount", "amt", "tx_amount"])
fraud_col = find_col(transactions, ["is_fraud", "fraud", "label"])
ts_col = find_col(transactions, ["transaction_timestamp", "timestamp", "time", "date"])

# ---------------------------------------------------------
# 1. Duplicate Key Checks
# ---------------------------------------------------------
if not customers.empty and cust_pk:
    dup_c = int(customers[cust_pk].duplicated().sum())
    record_test(
        "TC01", "Duplicate Keys", f"No duplicate {cust_pk} in customers.csv",
        dup_c == 0, f"Duplicate count = {dup_c}"
    )
else:
    record_test("TC01", "Duplicate Keys", "customers.csv primary key check", False, "Missing file or key column")

if not merchants.empty and merch_pk:
    dup_m = int(merchants[merch_pk].duplicated().sum())
    record_test(
        "TC02", "Duplicate Keys", f"No duplicate {merch_pk} in merchants.csv",
        dup_m == 0, f"Duplicate count = {dup_m}"
    )
else:
    record_test("TC02", "Duplicate Keys", "merchants.csv primary key check", False, "Missing file or key column")

if not transactions.empty and tx_pk:
    dup_t = int(transactions[tx_pk].duplicated().sum())
    record_test(
        "TC03", "Duplicate Keys", f"No duplicate {tx_pk} in transactions.csv",
        dup_t == 0, f"Duplicate count = {dup_t}"
    )
else:
    record_test("TC03", "Duplicate Keys", "transactions.csv primary key check", False, "Missing file or key column")

# ---------------------------------------------------------
# 2. Missing Required Fields Checks
# ---------------------------------------------------------
req_cust = [c for c in [cust_pk] if c]
missing_cust = int(customers[req_cust].isna().sum().sum()) if (not customers.empty and req_cust) else -1
record_test(
    "TC04", "Missing Fields", "No missing required keys in customers.csv",
    missing_cust == 0, f"Missing required cells = {missing_cust}"
)

req_merch = [c for c in [merch_pk] if c]
missing_merch = int(merchants[req_merch].isna().sum().sum()) if (not merchants.empty and req_merch) else -1
record_test(
    "TC05", "Missing Fields", "No missing required keys in merchants.csv",
    missing_merch == 0, f"Missing required cells = {missing_merch}"
)

req_tx = [c for c in [tx_pk, tx_cust_fk, tx_merch_fk, amt_col, fraud_col, ts_col] if c]
if not transactions.empty and len(req_tx) >= 4:
    null_counts = transactions[req_tx].isna().sum()
    total_nulls = int(null_counts.sum())
    record_test(
        "TC06", "Missing Fields", f"No missing required fields in transactions.csv ({', '.join(req_tx)})",
        total_nulls == 0, f"Total missing cells = {total_nulls}"
    )
else:
    record_test("TC06", "Missing Fields", "Required fields exist in transactions.csv", False, "One or more required columns missing")

# ---------------------------------------------------------
# 3. Valid Value Ranges Checks
# ---------------------------------------------------------
if not transactions.empty and amt_col:
    neg_amt = int((pd.to_numeric(transactions[amt_col], errors="coerce") < 0).sum())
    record_test(
        "TC07", "Value Ranges", f"Transaction {amt_col} >= 0",
        neg_amt == 0, f"Negative amount rows = {neg_amt}"
    )
else:
    record_test("TC07", "Value Ranges", "Transaction amount range check", False, "Missing transactions or amount column")

if not transactions.empty and fraud_col:
    invalid_fraud = int((~transactions[fraud_col].isin([0, 1])).sum())
    record_test(
        "TC08", "Value Ranges", f"Fraud flag {fraud_col} strictly in {{0, 1}}",
        invalid_fraud == 0, f"Invalid flag rows = {invalid_fraud}"
    )
else:
    record_test("TC08", "Value Ranges", "Fraud flag binary range check", False, "Missing transactions or fraud column")

age_col = find_col(customers, ["age"])
if not customers.empty and age_col:
    ages = pd.to_numeric(customers[age_col], errors="coerce")
    bad_ages = int(((ages < 18) | (ages > 120) | ages.isna()).sum())
    record_test(
        "TC09", "Value Ranges", f"Customer {age_col} within [18, 120]",
        bad_ages == 0, f"Out-of-range age rows = {bad_ages}"
    )

limit_col = find_col(customers, ["credit_limit", "limit"])
if not customers.empty and limit_col:
    limits = pd.to_numeric(customers[limit_col], errors="coerce")
    bad_limits = int(((limits < 0) | limits.isna()).sum())
    record_test(
        "TC10", "Value Ranges", f"Customer {limit_col} >= 0",
        bad_limits == 0, f"Negative/null credit limit rows = {bad_limits}"
    )

# ---------------------------------------------------------
# 4. Python Total Equals SQL Total Reconciliation
# ---------------------------------------------------------
if os.path.exists(DB_PATH) and not transactions.empty and amt_col and fraud_col:
    conn = sqlite3.connect(DB_PATH)
    try:
        # Compare against cleaned transactions that satisfy valid FK references
        py_df = transactions.copy()
        if tx_cust_fk and cust_pk:
            py_df = py_df[py_df[tx_cust_fk].isin(customers[cust_pk])]
        if tx_merch_fk and merch_pk:
            py_df = py_df[py_df[tx_merch_fk].isin(merchants[merch_pk])]

        py_tx_count = int(len(py_df))
        py_total_amt = round(float(pd.to_numeric(py_df[amt_col], errors="coerce").sum()), 2)
        py_fraud_amt = round(float(pd.to_numeric(py_df.loc[py_df[fraud_col] == 1, amt_col], errors="coerce").sum()), 2)

        sql_row = conn.execute(
            "SELECT COUNT(*), ROUND(COALESCE(SUM(amount), 0), 2), "
            "ROUND(COALESCE(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 0), 2) "
            "FROM fact_transactions"
        ).fetchone()

        sql_tx_count, sql_total_amt, sql_fraud_amt = int(sql_row[0]), round(float(sql_row[1]), 2), round(float(sql_row[2]), 2)

        count_match = (py_tx_count == sql_tx_count)
        record_test(
            "TC11", "Python vs SQL Parity", "Python valid transaction count equals SQL fact_transactions count",
            count_match, f"Python={py_tx_count:,}, SQL={sql_tx_count:,}"
        )

        amt_match = np.isclose(py_total_amt, sql_total_amt, atol=0.01)
        record_test(
            "TC12", "Python vs SQL Parity", "Python total transaction volume equals SQL total volume",
            amt_match, f"Python={py_total_amt:,.2f}, SQL={sql_total_amt:,.2f}"
        )

        fraud_match = np.isclose(py_fraud_amt, sql_fraud_amt, atol=0.01)
        record_test(
            "TC13", "Python vs SQL Parity", "Python total fraud loss equals SQL total fraud loss",
            fraud_match, f"Python={py_fraud_amt:,.2f}, SQL={sql_fraud_amt:,.2f}"
        )
    finally:
        conn.close()
else:
    record_test(
        "TC11", "Python vs SQL Parity", "SQLite database exists for Python vs SQL reconciliation",
        False, f"'{DB_PATH}' not found or cleaned CSVs missing"
    )

# ---------------------------------------------------------
# 5. Referential Integrity (Every Fact Row Matches Dimension Row)
# ---------------------------------------------------------
if not transactions.empty and not customers.empty and tx_cust_fk and cust_pk:
    orphan_cust = int((~transactions[tx_cust_fk].isin(customers[cust_pk])).sum())
    record_test(
        "TC14", "Referential Integrity", f"Every transaction {tx_cust_fk} matches a row in customers.csv",
        orphan_cust == 0, f"Unmatched customer_id rows = {orphan_cust}"
    )

if not transactions.empty and not merchants.empty and tx_merch_fk and merch_pk:
    orphan_merch = int((~transactions[tx_merch_fk].isin(merchants[merch_pk])).sum())
    record_test(
        "TC15", "Referential Integrity", f"Every transaction {tx_merch_fk} matches a row in merchants.csv",
        orphan_merch == 0, f"Unmatched merchant_id rows = {orphan_merch}"
    )

if os.path.exists(DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    try:
        fk_violations = len(conn.execute("PRAGMA foreign_key_check;").fetchall())
        record_test(
            "TC16", "Referential Integrity", "SQLite PRAGMA foreign_key_check reports zero violations across star schema",
            fk_violations == 0, f"SQLite FK violations = {fk_violations}"
        )
    finally:
        conn.close()

# ---------------------------------------------------------
# Save Test Results to reports/test_results.csv
# ---------------------------------------------------------
results_df = pd.DataFrame(results)
results_df.to_csv(RESULTS_CSV, index=False)

passed_count = int((results_df["status"] == "PASS").sum())
failed_count = int((results_df["status"] == "FAIL").sum())
print(f"\nSummary: {passed_count} PASSED, {failed_count} FAILED out of {len(results_df)} tests.")
print(f"Saved test results to {RESULTS_CSV}")