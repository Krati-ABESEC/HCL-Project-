-- name: q1_fraud_by_category
-- Q1: Which merchant categories experience the highest total fraud loss and fraud rate?
SELECT
    m.category,
    COUNT(f.transaction_id) AS total_transactions,
    SUM(f.is_fraud) AS fraud_transactions,
    ROUND(100.0 * SUM(f.is_fraud) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount ELSE 0 END), 2) AS total_fraud_loss
FROM fact_transactions f
JOIN dim_merchant m ON f.merchant_id = m.merchant_id
GROUP BY m.category
ORDER BY total_fraud_loss DESC;

-- name: q2_customer_age_tier_fraud
-- Q2: How does fraud volume and average transaction value vary across customer age tiers?
SELECT
    CASE
        WHEN c.age < 25 THEN '18-24 (Young Adult)'
        WHEN c.age BETWEEN 25 AND 40 THEN '25-40 (Early Career)'
        WHEN c.age BETWEEN 41 AND 60 THEN '41-60 (Mid Career)'
        ELSE '60+ (Senior)'
    END AS age_group,
    COUNT(f.transaction_id) AS tx_count,
    SUM(f.is_fraud) AS fraud_count,
    ROUND(AVG(f.amount), 2) AS avg_tx_amount,
    ROUND(100.0 * SUM(f.is_fraud) / COUNT(f.transaction_id), 2) AS fraud_rate_pct
FROM fact_transactions f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY age_group
ORDER BY fraud_rate_pct DESC;

-- name: q3_monthly_fraud_mom_lag
-- Q3: What is the month-over-month change in fraud loss using the LAG window function?
WITH monthly_stats AS (
    SELECT
        d.year_num,
        d.month_num,
        d.month_name,
        ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount ELSE 0 END), 2) AS monthly_fraud_loss
    FROM fact_transactions f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.month_name
)
SELECT
    year_num,
    month_num,
    month_name,
    monthly_fraud_loss,
    LAG(monthly_fraud_loss, 1, 0) OVER (ORDER BY year_num, month_num) AS prev_month_fraud_loss,
    ROUND(
        monthly_fraud_loss - LAG(monthly_fraud_loss, 1, 0) OVER (ORDER BY year_num, month_num),
        2
    ) AS mom_loss_diff
FROM monthly_stats
ORDER BY year_num, month_num;

-- name: q4_customer_tx_velocity_lag
-- Q4: Which transactions show sudden spending spikes compared to the customer's immediately preceding transaction?
SELECT
    f.customer_id,
    c.full_name,
    f.transaction_id,
    f.transaction_timestamp,
    f.amount AS current_amount,
    LAG(f.amount) OVER (PARTITION BY f.customer_id ORDER BY f.transaction_timestamp) AS prev_tx_amount,
    ROUND(
        f.amount - LAG(f.amount) OVER (PARTITION BY f.customer_id ORDER BY f.transaction_timestamp),
        2
    ) AS amount_jump,
    f.is_fraud
FROM fact_transactions f
JOIN dim_customer c ON f.customer_id = c.customer_id
ORDER BY amount_jump DESC
LIMIT 50;

-- name: q5_weekend_vs_weekday_fraud
-- Q5: Are fraudulent transactions more frequent or higher in value on weekends versus weekdays?
SELECT
    CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(f.transaction_id) AS total_tx,
    SUM(f.is_fraud) AS fraud_tx,
    ROUND(100.0 * SUM(f.is_fraud) / COUNT(f.transaction_id), 2) AS fraud_rate_pct,
    ROUND(AVG(CASE WHEN f.is_fraud = 1 THEN f.amount END), 2) AS avg_fraud_amount
FROM fact_transactions f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY day_type;

-- name: q6_high_risk_merchants_by_city
-- Q6: Which top 15 merchants have the highest fraud rate among merchants with at least 10 transactions?
SELECT
    m.merchant_id,
    m.merchant_name,
    m.city,
    m.risk_level,
    COUNT(f.transaction_id) AS tx_count,
    SUM(f.is_fraud) AS fraud_count,
    ROUND(100.0 * SUM(f.is_fraud) / COUNT(f.transaction_id), 2) AS fraud_rate_pct
FROM fact_transactions f
JOIN dim_merchant m ON f.merchant_id = m.merchant_id
GROUP BY m.merchant_id, m.merchant_name, m.city, m.risk_level
HAVING COUNT(f.transaction_id) >= 10
ORDER BY fraud_rate_pct DESC, fraud_count DESC
LIMIT 15;

-- name: q7_credit_limit_utilization_risk
-- Q7: How often do single transactions exceed 50% of a customer's credit limit, and how strongly does that correlate with fraud?
SELECT
    CASE
        WHEN c.credit_limit = 0 THEN 'No Limit Recorded'
        WHEN (f.amount / c.credit_limit) > 0.50 THEN 'High Utilization (>50%)'
        WHEN (f.amount / c.credit_limit) BETWEEN 0.20 AND 0.50 THEN 'Moderate Utilization (20-50%)'
        ELSE 'Low Utilization (<20%)'
    END AS utilization_band,
    COUNT(f.transaction_id) AS total_tx,
    SUM(f.is_fraud) AS fraud_tx,
    ROUND(100.0 * SUM(f.is_fraud) / COUNT(f.transaction_id), 2) AS fraud_rate_pct
FROM fact_transactions f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY utilization_band
ORDER BY fraud_rate_pct DESC;