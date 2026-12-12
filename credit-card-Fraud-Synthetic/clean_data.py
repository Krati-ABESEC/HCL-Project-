import os
import zipfile
import pandas as pd
import numpy as np

# Configuration
ZIP_PATH = "credit_card_fraud_synthetic_dataset.zip"
RAW_DIR = "credit_card_fraud_synthetic/data/raw"
CLEAN_DIR = "data_clean"

os.makedirs(CLEAN_DIR, exist_ok=True)

# Extract zip archive if raw directory does not exist
if not os.path.exists(RAW_DIR) and os.path.exists(ZIP_PATH):
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        zf.extractall(".")

# Load raw datasets
customers = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"))
merchants = pd.read_csv(os.path.join(RAW_DIR, "merchants.csv"))
transactions = pd.read_csv(os.path.join(RAW_DIR, "transactions.csv"))

quality_log = []

def log_issue(issue: str, rule: str, count: int):
    quality_log.append({
        "Issue": issue,
        "Rule Applied": rule,
        "Rows Affected": int(count)
    })

# ---------------------------------------------------------
# 1. Clean customers.csv
# ---------------------------------------------------------
# Rule 1: Exact duplicate customer records
dup_cust_mask = customers.duplicated(keep="first")
log_issue(
    "customers: Exact duplicate rows",
    "Retain first occurrence and remove exact duplicate rows",
    dup_cust_mask.sum()
)
customers = customers[~dup_cust_mask].copy()

# Rule 2: Standardize text whitespace and casing
str_cols_cust = customers.select_dtypes(include=["object", "string"]).columns
trimmed_cust = pd.Series(False, index=customers.index)
for col in str_cols_cust:
    cleaned = customers[col].astype(str).str.strip()
    cleaned = cleaned.replace({"nan": np.nan, "None": np.nan, "": np.nan})
    changed = (customers[col].fillna("") != cleaned.fillna(""))
    trimmed_cust |= changed
    customers[col] = cleaned

log_issue(
    "customers: Leading/trailing whitespace or empty strings",
    "Strip whitespace and convert blank strings to NaN",
    trimmed_cust.sum()
)

# Rule 3: Invalid or negative numeric values (e.g., age, income, credit_limit)
for col in customers.select_dtypes(include=[np.number]).columns:
    if any(k in col.lower() for k in ["age", "income", "limit", "score", "balance"]):
        neg_mask = customers[col] < 0
        if neg_mask.any():
            customers.loc[neg_mask, col] = customers.loc[neg_mask, col].abs()
            log_issue(
                f"customers: Negative values in {col}",
                f"Convert negative {col} values to positive using absolute value",
                neg_mask.sum()
            )
        na_mask = customers[col].isna()
        if na_mask.any():
            median_val = customers[col].median()
            customers.loc[na_mask, col] = median_val
            log_issue(
                f"customers: Missing numeric values in {col}",
                f"Impute missing {col} values with column median ({median_val})",
                na_mask.sum()
            )

# Rule 4: Missing categorical values in customers
for col in customers.select_dtypes(include=["object", "string"]).columns:
    if "id" not in col.lower():
        na_mask = customers[col].isna()
        if na_mask.any():
            customers.loc[na_mask, col] = "Unknown"
            log_issue(
                f"customers: Missing values in {col}",
                f"Impute missing {col} values with 'Unknown'",
                na_mask.sum()
            )

# ---------------------------------------------------------
# 2. Clean merchants.csv
# ---------------------------------------------------------
# Rule 5: Exact duplicate merchant records
dup_merch_mask = merchants.duplicated(keep="first")
log_issue(
    "merchants: Exact duplicate rows",
    "Retain first occurrence and remove exact duplicate rows",
    dup_merch_mask.sum()
)
merchants = merchants[~dup_merch_mask].copy()

# Rule 6: Standardize text whitespace and casing
str_cols_merch = merchants.select_dtypes(include=["object", "string"]).columns
trimmed_merch = pd.Series(False, index=merchants.index)
for col in str_cols_merch:
    cleaned = merchants[col].astype(str).str.strip()
    cleaned = cleaned.replace({"nan": np.nan, "None": np.nan, "": np.nan})
    changed = (merchants[col].fillna("") != cleaned.fillna(""))
    trimmed_merch |= changed
    merchants[col] = cleaned

log_issue(
    "merchants: Leading/trailing whitespace or empty strings",
    "Strip whitespace and convert blank strings to NaN",
    trimmed_merch.sum()
)

# Rule 7: Missing values in merchants
for col in merchants.columns:
    if "id" in col.lower():
        continue
    na_mask = merchants[col].isna()
    if na_mask.any():
        if pd.api.types.is_numeric_dtype(merchants[col]):
            fill_val = merchants[col].median()
            merchants.loc[na_mask, col] = fill_val
            log_issue(
                f"merchants: Missing numeric values in {col}",
                f"Impute missing {col} values with column median ({fill_val})",
                na_mask.sum()
            )
        else:
            merchants.loc[na_mask, col] = "Unknown"
            log_issue(
                f"merchants: Missing categorical values in {col}",
                f"Impute missing {col} values with 'Unknown'",
                na_mask.sum()
            )

# ---------------------------------------------------------
# 3. Clean transactions.csv
# ---------------------------------------------------------
# Rule 8: Exact duplicate transaction rows
dup_tx_mask = transactions.duplicated(keep="first")
log_issue(
    "transactions: Exact duplicate rows",
    "Retain first occurrence and remove exact duplicate rows",
    dup_tx_mask.sum()
)
transactions = transactions[~dup_tx_mask].copy()

# Rule 9: Standardize string columns in transactions
str_cols_tx = transactions.select_dtypes(include=["object", "string"]).columns
trimmed_tx = pd.Series(False, index=transactions.index)
for col in str_cols_tx:
    cleaned = transactions[col].astype(str).str.strip()
    cleaned = cleaned.replace({"nan": np.nan, "None": np.nan, "": np.nan})
    changed = (transactions[col].fillna("") != cleaned.fillna(""))
    trimmed_tx |= changed
    transactions[col] = cleaned

log_issue(
    "transactions: Leading/trailing whitespace or empty strings",
    "Strip whitespace and convert blank strings to NaN",
    trimmed_tx.sum()
)

# Rule 10: Negative or missing transaction amounts
amount_cols = [c for c in transactions.columns if "amount" in c.lower() or "amt" in c.lower()]
for col in amount_cols:
    transactions[col] = pd.to_numeric(transactions[col], errors="coerce")
    neg_mask = transactions[col] < 0
    if neg_mask.any():
        transactions.loc[neg_mask, col] = transactions.loc[neg_mask, col].abs()
        log_issue(
            f"transactions: Negative values in {col}",
            f"Convert negative {col} values to positive using absolute value",
            neg_mask.sum()
        )
    na_mask = transactions[col].isna()
    if na_mask.any():
        median_amt = transactions[col].median()
        transactions.loc[na_mask, col] = median_amt
        log_issue(
            f"transactions: Missing values in {col}",
            f"Impute missing {col} values with column median ({median_amt:.2f})",
            na_mask.sum()
        )

# Rule 11: Malformed or unparseable timestamps
time_cols = [c for c in transactions.columns if any(k in c.lower() for k in ["time", "date", "timestamp"])]
for col in time_cols:
    parsed = pd.to_datetime(transactions[col], errors="coerce", format="mixed")
    invalid_ts = parsed.isna() & transactions[col].notna()
    missing_ts = parsed.isna()
    if missing_ts.any():
        # Forward-fill then back-fill timestamps so no rows are dropped
        parsed = parsed.ffill().bfill()
        log_issue(
            f"transactions: Invalid or missing timestamps in {col}",
            f"Parse to ISO datetime and impute unparseable/missing values via ffill/bfill",
            missing_ts.sum()
        )
    transactions[col] = parsed.dt.strftime("%Y-%m-%d %H:%M:%S")

# Rule 12: Normalize target fraud flag column (if present)
fraud_cols = [c for c in transactions.columns if "fraud" in c.lower() or "label" in c.lower()]
for col in fraud_cols:
    mapping = {"true": 1, "false": 0, "yes": 1, "no": 0, "1": 1, "0": 0, "1.0": 1, "0.0": 0}
    raw_str = transactions[col].astype(str).str.lower().str.strip()
    mapped = raw_str.map(mapping)
    invalid_flag = mapped.isna()
    if invalid_flag.any():
        mapped = mapped.fillna(0)
        log_issue(
            f"transactions: Invalid or missing values in {col}",
            f"Normalize boolean/string flags to binary 0/1 and default missing to 0",
            invalid_flag.sum()
        )
    transactions[col] = mapped.astype(int)

# Rule 13: Referential integrity flags (orphan customer_id or merchant_id)
cust_id_col = next((c for c in customers.columns if "customer" in c.lower() and "id" in c.lower()), None)
if cust_id_col and cust_id_col in transactions.columns:
    orphan_cust = ~transactions[cust_id_col].isin(customers[cust_id_col])
    transactions["is_valid_customer_ref"] = ~orphan_cust
    log_issue(
        f"transactions: Orphan {cust_id_col} references",
        f"Flag rows with unknown {cust_id_col} via 'is_valid_customer_ref' without dropping rows",
        orphan_cust.sum()
    )

merch_id_col = next((c for c in merchants.columns if "merchant" in c.lower() and "id" in c.lower()), None)
if merch_id_col and merch_id_col in transactions.columns:
    orphan_merch = ~transactions[merch_id_col].isin(merchants[merch_id_col])
    transactions["is_valid_merchant_ref"] = ~orphan_merch
    log_issue(
        f"transactions: Orphan {merch_id_col} references",
        f"Flag rows with unknown {merch_id_col} via 'is_valid_merchant_ref' without dropping rows",
        orphan_merch.sum()
    )

# Rule 14: Impute remaining missing categorical fields in transactions
for col in transactions.select_dtypes(include=["object", "string"]).columns:
    if "id" not in col.lower():
        na_mask = transactions[col].isna()
        if na_mask.any():
            transactions.loc[na_mask, col] = "Unknown"
            log_issue(
                f"transactions: Missing values in {col}",
                f"Impute missing {col} values with 'Unknown'",
                na_mask.sum()
            )

# ---------------------------------------------------------
# 4. Save clean datasets and quality log
# ---------------------------------------------------------
customers.to_csv(os.path.join(CLEAN_DIR, "customers.csv"), index=False)
merchants.to_csv(os.path.join(CLEAN_DIR, "merchants.csv"), index=False)
transactions.to_csv(os.path.join(CLEAN_DIR, "transactions.csv"), index=False)

log_df = pd.DataFrame(quality_log, columns=["Issue", "Rule Applied", "Rows Affected"])
log_df.to_csv(os.path.join(CLEAN_DIR, "data_quality_log.csv"), index=False)