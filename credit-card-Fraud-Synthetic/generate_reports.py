"""
ASSUMPTIONS:
1. Input files are located in 'data_clean/' (customers.csv, merchants.csv, transactions.csv)
   and were produced by clean_data.py.
2. Column names follow standard fraud-dataset conventions; helper lookups dynamically resolve
   minor naming variants (e.g., 'amount' vs 'amt', 'state'/'city' for region, 'category' for
   merchant category).
3. 'Region' is derived from customer 'state' (falling back to customer 'city' or merchant
   'country'/'city' if 'state' is unavailable).
4. 'Problem Area' represents operational/data-quality and risk segments: transactions are
   grouped into data-integrity/risk buckets (e.g., 'Orphan Customer/Merchant Ref',
   'High-Risk Merchant', 'Medium-Risk Merchant', 'Low-Risk / Standard') so both fraud
   exposure and pipeline anomalies are surfaced in one view.
5. Currency values are formatted in standard numeric units (2 decimal places) without assuming
   a specific currency symbol unless present in the data.
"""

import json
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Configuration
CLEAN_DIR = "data_clean"
CHARTS_DIR = "charts"
REPORT_PATH = "reports.json"

os.makedirs(CHARTS_DIR, exist_ok=True)

# 1. Load cleaned datasets
customers = pd.read_csv(os.path.join(CLEAN_DIR, "customers.csv"))
merchants = pd.read_csv(os.path.join(CLEAN_DIR, "merchants.csv"))
transactions = pd.read_csv(os.path.join(CLEAN_DIR, "transactions.csv"))

# Helper to locate column names flexibly
def find_col(df: pd.DataFrame, candidates: list[str], default: str | None = None) -> str | None:
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    for cand in candidates:
        for col_lower, orig_col in lower_map.items():
            if cand.lower() in col_lower:
                return orig_col
    return default

cust_id_col = find_col(transactions, ["customer_id", "cust_id"])
merch_id_col = find_col(transactions, ["merchant_id", "merch_id"])
amt_col = find_col(transactions, ["amount", "amt", "tx_amount"])
fraud_col = find_col(transactions, ["is_fraud", "fraud", "label"])
ts_col = find_col(transactions, ["transaction_timestamp", "timestamp", "time", "date"])

# Merge transactions with customer and merchant dimensions
df = transactions.copy()
if cust_id_col and cust_id_col in customers.columns:
    df = df.merge(customers, on=cust_id_col, how="left", suffixes=("", "_cust"))
if merch_id_col and merch_id_col in merchants.columns:
    df = df.merge(merchants, on=merch_id_col, how="left", suffixes=("", "_merch"))

# Ensure numeric types for calculations
df[amt_col] = pd.to_numeric(df[amt_col], errors="coerce").fillna(0.0)
df[fraud_col] = pd.to_numeric(df[fraud_col], errors="coerce").fillna(0).astype(int)
df["_parsed_ts"] = pd.to_datetime(df[ts_col], errors="coerce")

# Resolve analytical dimensions based on stated assumptions
region_col = find_col(df, ["state", "region", "city", "country"])
if not region_col:
    df["region"] = "Unknown"
    region_col = "region"
df[region_col] = df[region_col].fillna("Unknown").astype(str)

category_col = find_col(df, ["category", "merchant_category", "mcc"])
if not category_col:
    df["category"] = "Unknown"
    category_col = "category"
df[category_col] = df[category_col].fillna("Unknown").astype(str)

# Construct 'problem_area' classification combining referential integrity & merchant risk
risk_col = find_col(df, ["risk_level", "risk"])
valid_cust_col = find_col(df, ["is_valid_customer_ref"])
valid_merch_col = find_col(df, ["is_valid_merchant_ref"])

def classify_problem_area(row) -> str:
    if valid_cust_col and row.get(valid_cust_col) in (False, 0, "False"):
        return "Orphan Customer ID"
    if valid_merch_col and row.get(valid_merch_col) in (False, 0, "False"):
        return "Orphan Merchant ID"
    if risk_col and pd.notna(row.get(risk_col)):
        risk_val = str(row[risk_col]).strip()
        if risk_val and risk_val != "Unknown":
            return f"{risk_val} Risk Merchant"
    if row[amt_col] > df[amt_col].quantile(0.95):
        return "High-Value Outlier (>95th Pct)"
    return "Standard / Verified"

df["problem_area"] = df.apply(classify_problem_area, axis=1)

# ---------------------------------------------------------
# 2. Compute KPIs and save to reports.json
# ---------------------------------------------------------
total_tx = int(len(df))
fraud_df = df[df[fraud_col] == 1]
legit_df = df[df[fraud_col] == 0]

total_volume = float(df[amt_col].sum())
fraud_loss = float(fraud_df[amt_col].sum())
fraud_tx_count = int(len(fraud_df))

# Top breakdown summaries
top_region_fraud = (
    fraud_df.groupby(region_col)[amt_col].sum().sort_values(ascending=False)
)
top_category_fraud = (
    fraud_df.groupby(category_col)[amt_col].sum().sort_values(ascending=False)
)
problem_area_summary = (
    df.groupby("problem_area")
    .agg(
        transactions=(amt_col, "count"),
        fraud_cases=(fraud_col, "sum"),
        fraud_loss=(amt_col, lambda s: float(s[df.loc[s.index, fraud_col] == 1].sum()))
    )
    .reset_index()
    .to_dict(orient="records")
)

kpis = {
    "summary_kpis": {
        "total_transactions": total_tx,
        "fraudulent_transactions": fraud_tx_count,
        "legitimate_transactions": int(len(legit_df)),
        "fraud_rate_pct": round((fraud_tx_count / total_tx * 100) if total_tx else 0.0, 2),
        "total_transaction_volume": round(total_volume, 2),
        "total_fraud_loss": round(fraud_loss, 2),
        "fraud_loss_share_pct": round((fraud_loss / total_volume * 100) if total_volume else 0.0, 2),
        "avg_transaction_amount": round(float(df[amt_col].mean()) if total_tx else 0.0, 2),
        "avg_fraud_transaction_amount": round(float(fraud_df[amt_col].mean()) if fraud_tx_count else 0.0, 2),
        "avg_legit_transaction_amount": round(float(legit_df[amt_col].mean()) if len(legit_df) else 0.0, 2),
        "unique_customers": int(df[cust_id_col].nunique()) if cust_id_col else 0,
        "unique_merchants": int(df[merch_id_col].nunique()) if merch_id_col else 0
    },
    "top_risk_highlights": {
        "highest_loss_region": top_region_fraud.index[0] if not top_region_fraud.empty else "N/A",
        "highest_loss_region_amount": round(float(top_region_fraud.iloc[0]), 2) if not top_region_fraud.empty else 0.0,
        "highest_loss_category": top_category_fraud.index[0] if not top_category_fraud.empty else "N/A",
        "highest_loss_category_amount": round(float(top_category_fraud.iloc[0]), 2) if not top_category_fraud.empty else 0.0
    },
    "problem_area_breakdown": problem_area_summary
}

with open(REPORT_PATH, "w", encoding="utf-8") as f:
    json.dump(kpis, f, indent=4)
print(f"Saved KPIs to {REPORT_PATH}")

# ---------------------------------------------------------
# 3. Generate Four Charts Saved as PNG
# ---------------------------------------------------------
plt.style.use("seaborn-v0_8-whitegrid")

# Chart 1: Monthly Trend (Fraud Loss & Fraud Rate)
df["year_month"] = df["_parsed_ts"].dt.to_period("M").astype(str)
monthly = (
    df[df["year_month"] != "NaT"]
    .groupby("year_month")
    .agg(
        total_tx=(amt_col, "count"),
        fraud_tx=(fraud_col, "sum"),
        fraud_loss=(amt_col, lambda s: float(s[df.loc[s.index, fraud_col] == 1].sum()))
    )
    .sort_index()
)

fig, ax1 = plt.subplots(figsize=(10, 5))
ax1.plot(monthly.index, monthly["fraud_loss"], marker="o", color="#d62728", linewidth=2, label="Fraud Loss ($)")
ax1.set_title("Monthly Fraud Loss Trend", fontsize=14, fontweight="bold")
ax1.set_xlabel("Month (YYYY-MM)", fontsize=11)
ax1.set_ylabel("Total Fraud Loss", fontsize=11, color="#d62728")
ax1.tick_params(axis="x", rotation=45)
ax1.legend(loc="upper left")
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "1_monthly_trend.png"), dpi=300)
plt.close()

# Chart 2: By Region (Top 10 Regions by Fraud Loss)
by_region = (
    df.groupby(region_col)
    .agg(fraud_loss=(amt_col, lambda s: float(s[df.loc[s.index, fraud_col] == 1].sum())))
    .sort_values("fraud_loss", ascending=False)
    .head(10)
    .iloc[::-1]  # Reverse for horizontal bar readability
)

fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(by_region.index, by_region["fraud_loss"], color="#1f77b4")
ax.set_title("Top Regions by Fraud Loss", fontsize=14, fontweight="bold")
ax.set_xlabel("Total Fraud Loss", fontsize=11)
ax.set_ylabel("Region", fontsize=11)
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "2_by_region.png"), dpi=300)
plt.close()

# Chart 3: By Category (Top 10 Merchant Categories by Fraud Loss)
by_category = (
    df.groupby(category_col)
    .agg(fraud_loss=(amt_col, lambda s: float(s[df.loc[s.index, fraud_col] == 1].sum())))
    .sort_values("fraud_loss", ascending=False)
    .head(10)
    .iloc[::-1]
)

fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(by_category.index, by_category["fraud_loss"], color="#ff7f0e")
ax.set_title("Fraud Loss by Merchant Category", fontsize=14, fontweight="bold")
ax.set_xlabel("Total Fraud Loss", fontsize=11)
ax.set_ylabel("Merchant Category", fontsize=11)
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "3_by_category.png"), dpi=300)
plt.close()

# Chart 4: By Problem Area (Fraud Rate % vs. Transaction Volume)
by_problem = (
    df.groupby("problem_area")
    .agg(
        total_tx=(amt_col, "count"),
        fraud_tx=(fraud_col, "sum")
    )
)
by_problem["fraud_rate_pct"] = (by_problem["fraud_tx"] / by_problem["total_tx"] * 100).round(2)
by_problem = by_problem.sort_values("fraud_rate_pct", ascending=False)

fig, ax = plt.subplots(figsize=(10, 5))
bars = ax.bar(by_problem.index, by_problem["fraud_rate_pct"], color="#9467bd")
ax.set_title("Fraud Rate (%) by Operational & Risk Problem Area", fontsize=14, fontweight="bold")
ax.set_xlabel("Problem Area", fontsize=11)
ax.set_ylabel("Fraud Rate (%)", fontsize=11)
ax.tick_params(axis="x", rotation=20)
for bar in bars:
    height = bar.get_height()
    ax.annotate(
        f"{height:.2f}%",
        xy=(bar.get_x() + bar.get_width() / 2, height),
        xytext=(0, 3),
        textcoords="offset points",
        ha="center",
        fontsize=9
    )
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "4_by_problem_area.png"), dpi=300)
plt.close()

print(f"Saved 4 PNG charts to '{CHARTS_DIR}/'")