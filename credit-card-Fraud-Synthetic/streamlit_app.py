import os
import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="Credit Card Fraud Analytics Dashboard",
    page_icon="💳",
    layout="wide"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLEAN_DIR = os.path.join(BASE_DIR, "data_clean")

# ---------------------------------------------------------
# Data Loading & Merging
# ---------------------------------------------------------
@st.cache_data
def load_clean_data(clean_dir: str) -> pd.DataFrame:
    tx_path = os.path.join(clean_dir, "transactions.csv")
    cust_path = os.path.join(clean_dir, "customers.csv")
    merch_path = os.path.join(clean_dir, "merchants.csv")

    if not os.path.exists(tx_path):
        st.error(f"Missing required file: '{tx_path}'. Run clean_data.py first.")
        st.stop()

    transactions = pd.read_csv(tx_path)
    df = transactions.copy()

    # Merge customers if available
    if os.path.exists(cust_path):
        customers = pd.read_csv(cust_path)
        cust_id_col = next(
            (c for c in df.columns if "customer" in c.lower() and "id" in c.lower() and c in customers.columns),
            None
        )
        if cust_id_col:
            df = df.merge(customers, on=cust_id_col, how="left", suffixes=("", "_customer"))

    # Merge merchants if available
    if os.path.exists(merch_path):
        merchants = pd.read_csv(merch_path)
        merch_id_col = next(
            (c for c in df.columns if "merchant" in c.lower() and "id" in c.lower() and c in merchants.columns),
            None
        )
        if merch_id_col:
            df = df.merge(merchants, on=merch_id_col, how="left", suffixes=("", "_merchant"))

    # Parse datetime columns if present
    for col in df.columns:
        if any(k in col.lower() for k in ["time", "date", "timestamp"]):
            parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().mean() > 0.5:
                df[col] = parsed

    return df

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

df = load_clean_data(CLEAN_DIR)

# ---------------------------------------------------------
# Sidebar Filters for Every Field
# ---------------------------------------------------------
st.sidebar.header("Filter Dataset (All Fields)")
st.sidebar.caption("Filters dynamically apply across all KPIs and charts.")

filtered_df = df.copy()

for col in df.columns:
    series = filtered_df[col]
    col_lower = col.lower()

    # 1. Datetime fields -> Date range selector
    if pd.api.types.is_datetime64_any_dtype(df[col]):
        valid_dates = df[col].dropna()
        if not valid_dates.empty:
            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()
            if min_date < max_date:
                date_range = st.sidebar.date_input(
                    f"{col}",
                    value=(min_date, max_date),
                    min_value=min_date,
                    max_value=max_date,
                    key=f"filter_{col}"
                )
                if isinstance(date_range, tuple) and len(date_range) == 2:
                    start_d, end_d = date_range
                    filtered_df = filtered_df[
                        (filtered_df[col].dt.date >= start_d) & (filtered_df[col].dt.date <= end_d)
                    ]

    # 2. Boolean or binary flag fields -> Multiselect
    elif pd.api.types.is_bool_dtype(df[col]) or set(df[col].dropna().unique()).issubset({0, 1}):
        options = sorted(df[col].dropna().unique().tolist())
        if len(options) > 1:
            selected = st.sidebar.multiselect(
                f"{col}",
                options=options,
                default=options,
                key=f"filter_{col}"
            )
            if selected:
                filtered_df = filtered_df[filtered_df[col].isin(selected)]

    # 3. Numeric fields -> Min/Max range slider
    elif pd.api.types.is_numeric_dtype(df[col]):
        valid_nums = df[col].dropna()
        if not valid_nums.empty:
            min_val = float(valid_nums.min())
            max_val = float(valid_nums.max())
            if min_val < max_val:
                if pd.api.types.is_integer_dtype(df[col]):
                    sel_range = st.sidebar.slider(
                        f"{col}",
                        min_value=int(min_val),
                        max_value=int(max_val),
                        value=(int(min_val), int(max_val)),
                        key=f"filter_{col}"
                    )
                else:
                    sel_range = st.sidebar.slider(
                        f"{col}",
                        min_value=min_val,
                        max_value=max_val,
                        value=(min_val, max_val),
                        key=f"filter_{col}"
                    )
                filtered_df = filtered_df[
                    (filtered_df[col] >= sel_range[0]) & (filtered_df[col] <= sel_range[1])
                ]

    # 4. Categorical / Text fields -> Multiselect (low cardinality) or text search (high cardinality IDs/names)
    else:
        non_null = df[col].dropna().astype(str)
        unique_vals = sorted(non_null.unique().tolist())
        if 1 < len(unique_vals) <= 50 and "id" not in col_lower:
            selected = st.sidebar.multiselect(
                f"{col}",
                options=unique_vals,
                default=unique_vals,
                key=f"filter_{col}"
            )
            if selected:
                filtered_df = filtered_df[filtered_df[col].astype(str).isin(selected)]
        elif len(unique_vals) > 1:
            search_term = st.sidebar.text_input(
                f"{col} (contains)",
                value="",
                key=f"filter_{col}"
            ).strip()
            if search_term:
                filtered_df = filtered_df[
                    filtered_df[col].astype(str).str.contains(search_term, case=False, na=False)
                ]

# ---------------------------------------------------------
# Header & Data Source Caption
# ---------------------------------------------------------
st.title("💳 Credit Card Fraud Detection & Risk Analytics")
st.caption("Data Source: Cleaned Credit Card Fraud Synthetic Dataset (`data_clean/transactions.csv`, `data_clean/customers.csv`, `data_clean/merchants.csv`).")

if filtered_df.empty:
    st.warning("No records match the current sidebar filter selection. Adjust your filters to view KPIs and charts.")
    st.stop()

# Resolve key analytical columns
amt_col = find_col(filtered_df, ["amount", "amt", "tx_amount"])
fraud_col = find_col(filtered_df, ["is_fraud", "fraud", "label"])
ts_col = find_col(filtered_df, ["transaction_timestamp", "timestamp", "time", "date"])
cat_col = find_col(filtered_df, ["category", "merchant_category", "mcc"])
region_col = find_col(filtered_df, ["state", "region", "city", "country"])

# ---------------------------------------------------------
# 4 KPI Cards (KPI Tiles)
# ---------------------------------------------------------
total_tx = len(filtered_df)
total_volume = float(filtered_df[amt_col].sum()) if amt_col else 0.0
fraud_df = filtered_df[filtered_df[fraud_col] == 1] if fraud_col else pd.DataFrame()
fraud_tx = len(fraud_df)
fraud_rate = (fraud_tx / total_tx * 100) if total_tx > 0 else 0.0
fraud_loss = float(fraud_df[amt_col].sum()) if (amt_col and not fraud_df.empty) else 0.0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Transactions", f"{total_tx:,}")
col2.metric("Total Volume", f"${total_volume:,.2f}")
col3.metric("Fraud Rate", f"{fraud_rate:.2f}%", delta=f"{fraud_tx:,} fraud tx", delta_color="inverse")
col4.metric("Total Fraud Loss", f"${fraud_loss:,.2f}")

st.divider()

# ---------------------------------------------------------
# 3 Interactive Charts Updating with Filters
# ---------------------------------------------------------
chart_col1, chart_col2 = st.columns(2)

# Chart 1: Monthly Fraud Loss Trend
with chart_col1:
    st.subheader("1. Monthly Fraud Loss Trend")
    if ts_col and amt_col and fraud_col and pd.api.types.is_datetime64_any_dtype(filtered_df[ts_col]):
        temp_ts = filtered_df.dropna(subset=[ts_col]).copy()
        temp_ts["year_month"] = temp_ts[ts_col].dt.to_period("M").astype(str)
        monthly = (
            temp_ts.groupby("year_month")
            .apply(lambda g: float(g.loc[g[fraud_col] == 1, amt_col].sum()))
            .sort_index()
        )
        fig1, ax1 = plt.subplots(figsize=(6, 4))
        ax1.plot(monthly.index, monthly.values, marker="o", color="#d62728", linewidth=2)
        ax1.set_title("Monthly Fraud Loss Over Time")
        ax1.set_xlabel("Month (YYYY-MM)")
        ax1.set_ylabel("Fraud Loss ($)")
        ax1.tick_params(axis="x", rotation=45)
        ax1.grid(True, linestyle="--", alpha=0.5)
        plt.tight_layout()
        st.pyplot(fig1)
    else:
        st.info("Timestamp or amount column unavailable for monthly trend chart.")

# Chart 2: Top Merchant Categories by Fraud Loss
with chart_col2:
    st.subheader("2. Fraud Loss by Merchant Category")
    if cat_col and amt_col and fraud_col:
        cat_loss = (
            filtered_df.groupby(cat_col)
            .apply(lambda g: float(g.loc[g[fraud_col] == 1, amt_col].sum()))
            .sort_values(ascending=False)
            .head(10)
            .iloc[::-1]
        )
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        ax2.barh(cat_loss.index.astype(str), cat_loss.values, color="#ff7f0e")
        ax2.set_title("Top Merchant Categories by Fraud Loss")
        ax2.set_xlabel("Fraud Loss ($)")
        ax2.set_ylabel("Category")
        ax2.grid(True, axis="x", linestyle="--", alpha=0.5)
        plt.tight_layout()
        st.pyplot(fig2)
    else:
        st.info("Category column unavailable for category breakdown chart.")

# Chart 3: Top Regions by Fraud Loss
st.subheader("3. Fraud Loss by Region")
if region_col and amt_col and fraud_col:
    reg_loss = (
        filtered_df.groupby(region_col)
        .apply(lambda g: float(g.loc[g[fraud_col] == 1, amt_col].sum()))
        .sort_values(ascending=False)
        .head(12)
    )
    fig3, ax3 = plt.subplots(figsize=(12, 4))
    ax3.bar(reg_loss.index.astype(str), reg_loss.values, color="#1f77b4")
    ax3.set_title("Top Regions by Fraud Loss")
    ax3.set_xlabel("Region")
    ax3.set_ylabel("Fraud Loss ($)")
    ax3.tick_params(axis="x", rotation=30)
    ax3.grid(True, axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    st.pyplot(fig3)
else:
    st.info("Region column unavailable for geographic breakdown chart.")

# Optional Data Preview
with st.expander("Preview Filtered Records"):
    st.dataframe(filtered_df.head(100), use_container_width=True)