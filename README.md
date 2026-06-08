# BNPL Payment Analytics

> End-to-end data analysis of a **Buy Now, Pay Later** installment payment platform — featuring SQL-driven business intelligence, Python visualizations, and a synthetic dataset modeled after real fintech patterns.

---

## Project Structure

```
bnpl-payment-analytics/
├── data/
│ ├── generate_data.py # Synthetic dataset generator
│ ├── customers.csv # 2,000 customers
│ ├── merchants.csv # 80 merchants
│ ├── orders.csv # 8,000 orders
│ ├── payments.csv # 40,000+ installment payments
│ └── bnpl_data.db # SQLite database
├── sql/
│ └── queries.sql # 10 production-ready SQL queries
├── analysis/
│ └── analyze.py # Python analysis + visualizations
├── outputs/ # Generated charts
└── README.md
```

---

## Dataset Schema

### `customers`
| Column | Type | Description |
|---|---|---|
| customer_id | TEXT | Unique customer ID |
| age_group | TEXT | Age bracket (18–24, 25–34, ...) |
| credit_score | INT | FICO-range score (300–850) |
| signup_date | DATE | Account creation date |
| state | TEXT | US state |
| is_active | INT | 1 = active, 0 = churned |

### `merchants`
| Column | Type | Description |
|---|---|---|
| merchant_id | TEXT | Unique merchant ID |
| category | TEXT | Product category |
| avg_order_value | FLOAT | Historical AOV |
| conversion_rate | FLOAT | Checkout conversion rate |
| joined_date | DATE | Merchant onboarding date |

### `orders`
| Column | Type | Description |
|---|---|---|
| order_id | TEXT | Unique order ID |
| customer_id | TEXT | FK → customers |
| merchant_id | TEXT | FK → merchants |
| order_amount | FLOAT | Total order value (USD) |
| order_date | DATE | Purchase date |
| installment_count | INT | 4, 6, or 8 installments |
| installment_amount | FLOAT | Per-installment amount |
| status | TEXT | completed / active / defaulted / refunded |
| platform | TEXT | web / mobile_ios / mobile_android |

### `payments`
| Column | Type | Description |
|---|---|---|
| payment_id | TEXT | Unique payment ID |
| order_id | TEXT | FK → orders |
| installment_number | INT | 1 to installment_count |
| amount | FLOAT | Installment amount (USD) |
| due_date | DATE | Scheduled due date |
| paid_date | DATE | Actual payment date (null if unpaid) |
| status | TEXT | paid / missed / pending / cancelled / refunded |
| late_fee | FLOAT | Fee applied for missed payments |

---

## SQL Queries Included

| # | Query | Business Question |
|---|---|---|
| 1 | Merchant Performance | Which merchants drive the most GMV? |
| 2 | Installment Health | Do longer plans lead to more missed payments? |
| 3 | Credit Band Segmentation | How does credit score correlate with default risk? |
| 4 | Monthly GMV Trend | How is platform revenue growing over time? |
| 5 | Platform Analysis | Web vs iOS vs Android: which converts better? |
| 6 | Category Risk & GMV | Which product categories are high-value vs high-risk? |
| 7 | Customer Lifetime Value | Who are the top 20 customers by total spend? |
| 8 | Payment Timing | How often do customers pay early, on-time, or late? |
| 9 | Cohort Retention | Do newer cohorts order more per customer? |
| 10 | Risk Dashboard | Which open orders have the highest default probability? |

---

## Key Findings

| KPI | Value |
|---|---|
| Total GMV | $911,375 |
| Average Order Value | $113.92 |
| Active Customers | 1,966 |
| Overall Default Rate | 8.99% |
| Completion Rate | 67.46% |

### Notable Insights
- **Deep subprime customers (<580 credit score)** show 3–4× higher default rates but only represent ~8% of the customer base
- **8-installment plans** carry the highest payment miss rate — longer repayment windows correlate with higher attrition
- **Electronics** generates the highest AOV but also the highest default rate among categories
- **Mobile platforms** slightly outperform web on completion rate, suggesting a more engaged buyer cohort

---

## Getting Started

### Requirements
```
Python 3.8+
pandas
matplotlib
sqlite3 (built-in)
```

### Install dependencies
```bash
pip install pandas matplotlib
```

### Generate dataset
```bash
python data/generate_data.py
```

### Run analysis
```bash
python analysis/analyze.py
```

### Run SQL queries directly
```bash
sqlite3 data/bnpl_data.db < sql/queries.sql
```
Or open `data/bnpl_data.db` in [DB Browser for SQLite](https://sqlitebrowser.org/).

---

## Tech Stack

- **Python** — data generation, analysis, visualization
- **SQL (SQLite)** — all business logic queries
- **pandas** — data manipulation
- **matplotlib** — charting
- **Git** — version control

---

## About

This project was built to demonstrate SQL and Python data analysis skills in a fintech context, simulating the kind of payment and risk analytics relevant to BNPL platforms. The dataset is fully synthetic but designed to reflect realistic patterns in installment payment behavior, merchant mix, and customer credit profiles.
