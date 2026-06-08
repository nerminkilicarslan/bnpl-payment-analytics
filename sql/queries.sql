-- ============================================================
-- BNPL Payment Analytics — Core SQL Queries
-- Database: SQLite (bnpl_data.db)
-- Author: [Your Name]
-- ============================================================


-- ============================================================
-- 1. MERCHANT PERFORMANCE: Top merchants by GMV & conversion
-- ============================================================
SELECT
    m.merchant_id,
    m.merchant_name,
    m.category,
    COUNT(o.order_id)                          AS total_orders,
    ROUND(SUM(o.order_amount), 2)              AS total_gmv,
    ROUND(AVG(o.order_amount), 2)              AS avg_order_value,
    m.conversion_rate,
    ROUND(
        SUM(CASE WHEN o.status = 'completed' THEN 1 ELSE 0 END) * 100.0
        / COUNT(o.order_id), 2
    )                                          AS completion_rate_pct
FROM merchants m
JOIN orders o ON m.merchant_id = o.merchant_id
GROUP BY m.merchant_id, m.merchant_name, m.category, m.conversion_rate
ORDER BY total_gmv DESC
LIMIT 15;


-- ============================================================
-- 2. INSTALLMENT HEALTH: Default & missed payment rates
-- ============================================================
SELECT
    o.installment_count,
    COUNT(DISTINCT o.order_id)                  AS total_orders,
    ROUND(AVG(o.order_amount), 2)               AS avg_order_value,
    SUM(CASE WHEN p.status = 'missed' THEN 1 ELSE 0 END)  AS missed_payments,
    COUNT(p.payment_id)                         AS total_payments,
    ROUND(
        SUM(CASE WHEN p.status = 'missed' THEN 1 ELSE 0 END) * 100.0
        / COUNT(p.payment_id), 2
    )                                           AS miss_rate_pct,
    ROUND(SUM(p.late_fee), 2)                   AS total_late_fees
FROM orders o
JOIN payments p ON o.order_id = p.order_id
GROUP BY o.installment_count
ORDER BY o.installment_count;


-- ============================================================
-- 3. CUSTOMER SEGMENTATION: RFM-style by credit score band
-- ============================================================
SELECT
    CASE
        WHEN c.credit_score >= 750 THEN 'Prime (750+)'
        WHEN c.credit_score >= 670 THEN 'Near-Prime (670–749)'
        WHEN c.credit_score >= 580 THEN 'Subprime (580–669)'
        ELSE                             'Deep Subprime (<580)'
    END                                          AS credit_band,
    COUNT(DISTINCT c.customer_id)                AS customers,
    COUNT(o.order_id)                            AS total_orders,
    ROUND(AVG(o.order_amount), 2)                AS avg_order_value,
    ROUND(SUM(o.order_amount), 2)                AS total_spend,
    ROUND(
        SUM(CASE WHEN o.status = 'defaulted' THEN 1 ELSE 0 END) * 100.0
        / COUNT(o.order_id), 2
    )                                            AS default_rate_pct
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
GROUP BY credit_band
ORDER BY default_rate_pct;


-- ============================================================
-- 4. MONTHLY GMV TREND: Revenue over time
-- ============================================================
SELECT
    STRFTIME('%Y-%m', o.order_date)            AS month,
    COUNT(o.order_id)                          AS total_orders,
    ROUND(SUM(o.order_amount), 2)              AS gmv,
    ROUND(AVG(o.order_amount), 2)              AS avg_order_value,
    COUNT(DISTINCT o.customer_id)              AS unique_customers,
    SUM(CASE WHEN o.status = 'defaulted' THEN 1 ELSE 0 END) AS defaults
FROM orders o
GROUP BY month
ORDER BY month;


-- ============================================================
-- 5. PLATFORM ANALYSIS: Web vs Mobile breakdown
-- ============================================================
SELECT
    platform,
    COUNT(order_id)                            AS total_orders,
    ROUND(SUM(order_amount), 2)                AS total_gmv,
    ROUND(AVG(order_amount), 2)                AS avg_order_value,
    ROUND(
        SUM(CASE WHEN status = 'defaulted' THEN 1 ELSE 0 END) * 100.0
        / COUNT(order_id), 2
    )                                          AS default_rate_pct,
    ROUND(
        SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) * 100.0
        / COUNT(order_id), 2
    )                                          AS completion_rate_pct
FROM orders
GROUP BY platform
ORDER BY total_gmv DESC;


-- ============================================================
-- 6. CATEGORY GMV & RISK: Which categories drive value vs risk?
-- ============================================================
SELECT
    m.category,
    COUNT(o.order_id)                          AS orders,
    ROUND(SUM(o.order_amount), 2)              AS gmv,
    ROUND(AVG(o.order_amount), 2)              AS avg_aov,
    ROUND(
        SUM(CASE WHEN o.status = 'defaulted' THEN 1 ELSE 0 END) * 100.0
        / COUNT(o.order_id), 2
    )                                          AS default_rate_pct,
    ROUND(SUM(p.late_fee), 2)                  AS total_late_fees
FROM merchants m
JOIN orders o   ON m.merchant_id = o.merchant_id
JOIN payments p ON o.order_id   = p.order_id
GROUP BY m.category
ORDER BY gmv DESC;


-- ============================================================
-- 7. CUSTOMER LIFETIME VALUE: Top 20 customers by spend
-- ============================================================
SELECT
    c.customer_id,
    c.age_group,
    c.credit_score,
    c.state,
    COUNT(o.order_id)                          AS total_orders,
    ROUND(SUM(o.order_amount), 2)              AS lifetime_spend,
    ROUND(AVG(o.order_amount), 2)              AS avg_order_value,
    MIN(o.order_date)                          AS first_order,
    MAX(o.order_date)                          AS last_order
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.age_group, c.credit_score, c.state
ORDER BY lifetime_spend DESC
LIMIT 20;


-- ============================================================
-- 8. PAYMENT TIMING: On-time vs late payment analysis
-- ============================================================
SELECT
    CASE
        WHEN julianday(p.paid_date) - julianday(p.due_date) < 0  THEN 'Early'
        WHEN julianday(p.paid_date) - julianday(p.due_date) = 0  THEN 'On-time'
        WHEN julianday(p.paid_date) - julianday(p.due_date) <= 7 THEN 'Late (1-7d)'
        ELSE                                                           'Very Late (7d+)'
    END                                        AS payment_timing,
    COUNT(*)                                   AS payment_count,
    ROUND(AVG(p.amount), 2)                    AS avg_payment_amount,
    ROUND(SUM(p.late_fee), 2)                  AS total_late_fees
FROM payments p
WHERE p.paid_date IS NOT NULL
GROUP BY payment_timing
ORDER BY payment_count DESC;


-- ============================================================
-- 9. COHORT RETENTION: Order frequency by signup quarter
-- ============================================================
SELECT
    CASE
        WHEN c.signup_date < '2021-07-01' THEN 'Q1-Q2 2021'
        WHEN c.signup_date < '2022-01-01' THEN 'Q3-Q4 2021'
        WHEN c.signup_date < '2022-07-01' THEN 'Q1-Q2 2022'
        WHEN c.signup_date < '2023-01-01' THEN 'Q3-Q4 2022'
        ELSE                                   'Q1-Q2 2023'
    END                                        AS signup_cohort,
    COUNT(DISTINCT c.customer_id)              AS cohort_size,
    COUNT(o.order_id)                          AS total_orders,
    ROUND(
        COUNT(o.order_id) * 1.0
        / COUNT(DISTINCT c.customer_id), 2
    )                                          AS orders_per_customer
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
GROUP BY signup_cohort
ORDER BY signup_cohort;


-- ============================================================
-- 10. RISK DASHBOARD: Orders with high default probability
--     (high amount + subprime credit + many installments)
-- ============================================================
SELECT
    o.order_id,
    o.customer_id,
    c.credit_score,
    o.order_amount,
    o.installment_count,
    o.status,
    m.category,
    ROUND(
        (1.0 / c.credit_score) * o.order_amount * o.installment_count * 1000
    , 4)                                       AS risk_score
FROM orders o
JOIN customers c  ON o.customer_id  = c.customer_id
JOIN merchants m  ON o.merchant_id  = m.merchant_id
WHERE c.credit_score < 620
  AND o.order_amount  > 200
  AND o.installment_count >= 6
ORDER BY risk_score DESC
LIMIT 25;
