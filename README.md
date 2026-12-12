Credit Card Fraud Detection & Risk Analytics

Problem

Raw credit card transaction, customer, and merchant datasets (customers.csv, merchants.csv, and transactions.csv) contain data quality anomalies—including exact duplicate records, leading/trailing whitespace, missing numeric and categorical values, negative sign errors in amounts/ages/limits, malformed timestamps, inconsistent boolean fraud labels, and orphan foreign key references—that prevent reliable analytical reporting and fraud risk monitoring. This project builds an end-to-end data cleaning, star-schema warehousing, automated testing, KPI reporting, and interactive dashboard pipeline without silently dropping records.

Key Results

Non-Destructive Data Cleaning & Audit Trail: Standardized all three raw datasets into data_clean/ and logged every remediation rule and affected row count in data_clean/data_quality_log.csv, preserving orphan references via boolean flags (is_valid_customer_ref, is_valid_merchant_ref) instead of dropping rows.

Relational Star Schema & SQL Analytics: Modeled fact_transactions surrounded by dim_customer, dim_merchant, and dim_date in SQLite (fraud_warehouse.db), executing 7 analytical queries (queries.sql) covering category fraud rates, age-tier risk, month-over-month LAG() fraud loss deltas, customer spending velocity spikes, weekend vs. weekday fraud patterns, high-risk merchants, and credit-limit utilization bands.

Automated KPI & Visual Reporting: Generated reports.json (summarizing total transactions, fraud rate %, total volume, total fraud loss, fraud vs. legitimate average ticket amounts, and problem-area breakdowns) alongside four high-resolution charts (1_monthly_trend.png, 2_by_region.png, 3_by_category.png, 4_by_problem_area.png).

Interactive Dashboard & Pipeline Verification: Built a filter-reactive Streamlit dashboard (streamlit_app.py) and an automated 16-test validation suite (test_pipeline.py) verifying primary key uniqueness, non-null required fields, valid value ranges, Python-to-SQL total reconciliation, and foreign key integrity (reports/test_results.csv).

Folder Structure Tree

credit-card-Fraud-Synthetic/
├── README.md
├── clean_data.py
├── schema.sql
├── queries.sql
├── run_pipeline.py
├── generate_reports.py
├── fraud_analysis_report.ipynb
├── streamlit_app.py
├── test_pipeline.py
├── fraud_warehouse.db
├── reports.json
├── data/
│   └── raw/
│       ├── README.txt
│       ├── customers.csv
│       ├── merchants.csv
│       └── transactions.csv
├── data_clean/
│   ├── customers.csv
│   ├── merchants.csv
│   ├── transactions.csv
│   └── data_quality_log.csv
├── query_results/
│   ├── q1_fraud_by_category.csv
│   ├── q2_customer_age_tier_fraud.csv
│   ├── q3_monthly_fraud_mom_lag.csv
│   ├── q4_customer_tx_velocity_lag.csv
│   ├── q5_weekend_vs_weekday_fraud.csv
│   ├── q6_high_risk_merchants_by_city.csv
│   └── q7_credit_limit_utilization_risk.csv
├── charts/
│   ├── 1_monthly_trend.png
│   ├── 2_by_region.png
│   ├── 3_by_category.png
│   └── 4_by_problem_area.png
└── reports/
    └── test_results.csv


How to Run in 5 Steps

Install Required Python Packages:

pip install pandas numpy matplotlib streamlit


Clean Raw Datasets & Generate Quality Log:

python clean_data.py


Build the SQLite Star Schema & Execute SQL Business Queries:

python run_pipeline.py


Generate JSON KPIs, PNG Charts & Run Pipeline Validation Tests:

python generate_reports.py
python test_pipeline.py


Launch the Interactive Streamlit Dashboard:

python -m streamlit run streamlit_app.py


Data Source

Dataset: Synthetic Credit Card Fraud Dataset (credit_card_fraud_synthetic_dataset.zip / data/raw/), comprising customers.csv, merchants.csv, and transactions.csv.

Assumptions

No Silent Row Drops: Only exact full-row duplicates are removed; records with missing attributes, malformed timestamps, or orphan foreign keys are imputed (median for numeric fields, 'Unknown' for categorical fields, ffill/bfill for timestamps) or flagged (is_valid_customer_ref, is_valid_merchant_ref).

Sign Correction: Negative values in inherently non-negative fields (amount, age, credit_limit) represent data entry sign errors and are corrected using absolute values.

Geographic & Problem Area Mapping: Geographic region is derived from customer state (falling back to city or country if unavailable). Operational problem_area segments classify transactions by referential integrity flags (Orphan Customer ID, Orphan Merchant ID), merchant risk_level, and high-value outliers (>95th percentile of transaction amount).

SQLite vs. Oracle Compatibility: The warehouse DDL and queries are implemented for SQLite (fraud_warehouse.db) with documented adjustments required for Oracle Database (such as VARCHAR2/NUMBER/TIMESTAMP types, removing ON UPDATE CASCADE, repeating CASE expressions in GROUP BY, FETCH FIRST N ROWS ONLY, and NULLS LAST).

AI Usage

Tool Used: Google Gemini (Gemini 3 Flash).

How It Was Used: Assisted in structuring the modular Python ETL pipeline (clean_data.py, run_pipeline.py, generate_reports.py), designing the SQLite star schema (schema.sql) and analytical SQL queries (queries.sql), converting the workflow into a documented Jupyter Notebook (fraud_analysis_report.ipynb), building the Streamlit dashboard (streamlit_app.py), creating the automated verification suite (test_pipeline.py), and drafting documentation (README.md). All generated code and outputs are verified locally via test_pipeline.py.

Demo Link

Local Streamlit App URL: http://localhost:8501 (available after running python -m streamlit run streamlit_app.py)


# Software Requirements Specification (SRS)

## Project: Credit Card Transaction and Fraud Pattern Analysis

Version 1.0 | Academic Project | BTech – 2nd Year, Data Analytics

## 1. Introduction

### 1.1 Purpose

The purpose of this project is to analyse credit card transaction data and identify patterns associated with potentially fraudulent transactions. The project will use Python for data generation, cleaning and analysis, Excel for basic data inspection, and Power BI for creating interactive dashboards.

The system will help users understand transaction trends, identify unusual spending patterns, analyse fraud distribution and generate meaningful business insights.

### 1.2 Project Scope

The project will work with a synthetic credit card transaction dataset containing customer, merchant and transaction information. It will focus on data quality management, exploratory data analysis, fraud pattern identification and visual reporting.

The project is designed as a data analytics solution, not a real-time fraud detection or banking transaction processing system.

## 2. Overall Description

### 2.1 Users

| User                  | Role                                                        |
| --------------------- | ----------------------------------------------------------- |
| Data Analyst          | Cleans, processes and analyses transaction data.            |
| Project Administrator | Manages project files and datasets.                         |
| Business Analyst      | Studies fraud patterns and interprets business insights.    |
| Management/User       | Views Power BI dashboards and understands analysis results. |

### 2.2 Assumptions

1. The project will use synthetically generated credit card transaction data.
2. The dataset will contain customer, merchant and transaction information.
3. Fraud labels will be available in the transaction dataset.
4. Python, Excel and Power BI will be installed and available.
5. Users will have basic knowledge of data analysis and dashboard interpretation.
6. The generated dataset will represent fictional transaction scenarios rather than actual banking activities.

### 2.3 Constraints

1. The project will use synthetic data instead of actual bank transaction records.
2. The analysis will be limited to the available dataset columns.
3. The project will not connect to any real banking or payment gateway system.
4. The system will not perform live fraud detection or automatically block transactions.
5. Dashboard performance will depend on the available computer hardware and dataset size.
6. The project will use Python, Excel and Power BI as its primary tools.

## 3. Functional Requirements

Functional requirements describe what the project must do.

| ID   | Requirement                                                                                                       | Priority |
| ---- | ----------------------------------------------------------------------------------------------------------------- | -------- |
| FR1  | The system shall generate synthetic customer, merchant and transaction datasets using Python.                     | High     |
| FR2  | The system shall store generated datasets in CSV format.                                                          | High     |
| FR3  | The system shall identify and remove duplicate transaction records.                                               | High     |
| FR4  | The system shall identify and handle missing values in the dataset.                                               | High     |
| FR5  | The system shall identify invalid transaction amounts, dates and fraud labels.                                    | High     |
| FR6  | The system shall standardise inconsistent text values in categorical columns.                                     | High     |
| FR7  | The system shall validate relationships between customer, merchant and transaction IDs.                           | High     |
| FR8  | The system shall calculate total transactions, fraudulent transactions and fraud percentage.                      | High     |
| FR9  | The system shall analyse transaction amounts and identify unusual spending patterns.                              | High     |
| FR10 | The system shall analyse fraud distribution across merchant categories and locations.                             | High     |
| FR11 | The system shall analyse transaction patterns based on date, time and payment method.                             | Medium   |
| FR12 | The system shall compare fraudulent and legitimate transactions.                                                  | High     |
| FR13 | The system shall generate graphical visualisations using Python and Power BI.                                     | High     |
| FR14 | The system shall provide interactive dashboards with filters for transaction category, location and fraud status. | High     |
| FR15 | The system shall generate business insights and recommendations based on the analysis.                            | High     |

## 4. Non-Functional Requirements

Non-functional requirements describe how well the project should perform and the quality standards it should maintain.

Each requirement includes a measurable method of evaluation.

| ID    | Requirement     | How it is measured                                                                                                                                    |
| ----- | --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR1  | Performance     | The complete 50,500-row transaction dataset should load and undergo basic cleaning within 30 seconds on the target laptop.                            |
| NFR2  | Accuracy        | Transaction totals and fraud counts displayed in Power BI must match the cleaned dataset.                                                             |
| NFR3  | Reliability     | The data generation script should produce identical datasets when executed repeatedly with the same random seed and environment.                      |
| NFR4  | Data Quality    | All intentionally injected duplicate, missing, invalid and inconsistent records should be detected or handled according to documented cleaning rules. |
| NFR5  | Usability       | A user should be able to apply dashboard filters and view updated charts without technical assistance.                                                |
| NFR6  | Maintainability | Python scripts should be organised into separate files for generation, cleaning and analysis.                                                         |
| NFR7  | Compatibility   | CSV files should be readable in Python, Microsoft Excel and Power BI.                                                                                 |
| NFR8  | Reproducibility | The complete data generation and cleaning workflow should run successfully using the documented setup instructions.                                   |
| NFR9  | Security        | No real customer names, card numbers, bank credentials or sensitive financial information should be stored.                                           |
| NFR10 | Scalability     | The data processing workflow should be designed so that the number of generated transactions can be increased through configuration.                  |

## 5. Data Requirements

The project will use three main datasets stored in CSV format.

### 5.1 Customer Dataset

| Attribute         | Data type | Description                |
| ----------------- | --------- | -------------------------- |
| customer_id       | String    | Unique customer identifier |
| age               | Integer   | Customer age               |
| gender            | String    | Customer gender            |
| city              | String    | Customer city              |
| state             | String    | Customer state             |
| account_type      | String    | Savings or Current         |
| registration_date | Date      | Account registration date  |

**Expected records:** 2,000

### 5.2 Merchant Dataset

| Attribute     | Data type | Description                |
| ------------- | --------- | -------------------------- |
| merchant_id   | String    | Unique merchant identifier |
| merchant_name | String    | Merchant name              |
| category      | String    | Merchant business category |
| city          | String    | Merchant city              |
| state         | String    | Merchant state             |

**Expected records:** 150

### 5.3 Transaction Dataset

| Attribute        | Data type | Description               |
| ---------------- | --------- | ------------------------- |
| transaction_id   | String    | Transaction identifier    |
| customer_id      | String    | Customer reference        |
| merchant_id      | String    | Merchant reference        |
| card_id          | String    | Card identifier           |
| transaction_date | Datetime  | Transaction date and time |
| amount           | Float     | Transaction amount        |
| payment_method   | String    | Payment method            |
| transaction_type | String    | Transaction type          |
| location         | String    | Transaction location      |
| device_type      | String    | Device used               |
| is_fraud         | Integer   | 0 = Legitimate, 1 = Fraud |
| fraud_type       | String    | Fraud category or None    |

**Expected records:** 50,500, including 500 intentionally duplicated rows.

### 5.4 Data Quality Requirements

The raw dataset shall contain intentionally introduced data quality problems for cleaning and analysis:

- Duplicate transaction records.
- Missing values in selected columns.
- Negative transaction amounts.
- Invalid fraud labels.
- Invalid future transaction dates.
- Inconsistent text formatting.
- Invalid payment method values.

The cleaned dataset shall be stored separately from the original raw dataset.

### 5.5 Data Relationships

The following relationships will be maintained:

- `customers.customer_id` → `transactions.customer_id`
- `merchants.merchant_id` → `transactions.merchant_id`

The transaction dataset will act as the central table for analysis.

## 6. Acceptance Criteria

The project will be considered successfully completed when the following conditions are satisfied.

| No.  | Acceptance criteria          | Expected result                                                                 |
| ---- | ---------------------------- | ------------------------------------------------------------------------------- |
| AC1  | Synthetic dataset generation | Three CSV files are generated successfully.                                     |
| AC2  | Dataset size                 | 2,000 customers, 150 merchants and 50,500 transaction rows are generated.       |
| AC3  | Duplicate detection          | All 500 intentionally inserted duplicate records are detected.                  |
| AC4  | Missing value handling       | Missing values are identified and handled using documented rules.               |
| AC5  | Invalid data detection       | Invalid amounts, dates and fraud labels are identified.                         |
| AC6  | Text standardisation         | Inconsistent categorical values are standardised.                               |
| AC7  | Data validation              | Customer and merchant references are validated against their respective tables. |
| AC8  | Fraud analysis               | Fraud counts and fraud percentages are calculated correctly.                    |
| AC9  | Exploratory analysis         | Transaction and fraud patterns are analysed using Python.                       |
| AC10 | Dashboard development        | An interactive Power BI dashboard is created successfully.                      |
| AC11 | Dashboard accuracy           | Dashboard KPIs match the cleaned dataset.                                       |
| AC12 | Business insights            | At least five business questions are answered using the analysis.               |
| AC13 | Documentation                | Project report, data dictionary and implementation steps are documented.        |

---

## 7. Expected Final Deliverables

| Deliverable        | Description                                       |
| ------------------ | ------------------------------------------------- |
| Raw datasets       | Original synthetic CSV files                      |
| Cleaned datasets   | Validated and processed CSV files                 |
| Python scripts     | Data generation, cleaning and analysis scripts    |
| Excel workbook     | Basic data inspection and summary analysis        |
| Power BI dashboard | Interactive fraud analysis dashboard              |
| Project report     | Methodology, findings, charts and recommendations |
| Documentation      | SRS, data dictionary and project instructions     |

## 8. Technology Stack

**Python**

NumPy, Pandas, Matplotlib and Seaborn

Data generation, cleaning and exploratory analysis.

---

**Microsoft Excel**

Data inspection, filtering and summary tables.

---

**Power BI**

Interactive dashboards, KPIs and business reporting.

**Final note:** This SRS defines a data analytics project rather than a production fraud detection application. The requirements are designed to be achievable with your current tools and project scope, while still demonstrating a complete and structured analytics workflow.

Reload response