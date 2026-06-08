"""
Synthetic BNPL (Buy Now, Pay Later) Dataset Generator
Simulates a realistic installment payment platform dataset.
"""

import pandas as pd
import numpy as np
import sqlite3
import os

np.random.seed(42)

N_CUSTOMERS = 2000
N_ORDERS = 8000
N_MERCHANTS = 80

# --- Customers ---
customer_ids = [f"C{str(i).zfill(5)}" for i in range(1, N_CUSTOMERS + 1)]
age_groups = np.random.choice(["18-24", "25-34", "35-44", "45-54", "55+"],
 N_CUSTOMERS, p=[0.22, 0.35, 0.25, 0.12, 0.06])
credit_scores = np.clip(np.random.normal(650, 80, N_CUSTOMERS).astype(int), 300, 850)
signup_dates = pd.date_range("2021-01-01", "2023-06-30", periods=N_CUSTOMERS)

customers = pd.DataFrame({
 "customer_id": customer_ids,
 "age_group": age_groups,
 "credit_score": credit_scores,
 "signup_date": signup_dates.strftime("%Y-%m-%d"),
 "state": np.random.choice(
 ["CA", "TX", "NY", "FL", "IL", "WA", "CO", "GA", "OH", "AZ"],
 N_CUSTOMERS, p=[0.18, 0.15, 0.13, 0.11, 0.08, 0.07, 0.06, 0.08, 0.07, 0.07]
 ),
 "is_active": np.random.choice([1, 0], N_CUSTOMERS, p=[0.82, 0.18])
})

# --- Merchants ---
merchant_ids = [f"M{str(i).zfill(4)}" for i in range(1, N_MERCHANTS + 1)]
categories = np.random.choice(
 ["Fashion", "Electronics", "Home & Garden", "Sports", "Beauty", "Toys", "Jewelry"],
 N_MERCHANTS, p=[0.25, 0.20, 0.15, 0.12, 0.13, 0.08, 0.07]
)
merchants = pd.DataFrame({
 "merchant_id": merchant_ids,
 "merchant_name": [f"Merchant_{mid}" for mid in merchant_ids],
 "category": categories,
 "avg_order_value": np.round(np.random.uniform(40, 350, N_MERCHANTS), 2),
 "conversion_rate": np.round(np.random.uniform(0.05, 0.22, N_MERCHANTS), 4),
 "joined_date": pd.date_range("2020-06-01", "2022-12-31", periods=N_MERCHANTS).strftime("%Y-%m-%d")
})

# --- Orders ---
order_ids = [f"ORD{str(i).zfill(6)}" for i in range(1, N_ORDERS + 1)]
order_customer_ids = np.random.choice(customer_ids, N_ORDERS)
order_merchant_ids = np.random.choice(merchant_ids, N_ORDERS)
order_amounts = np.round(np.random.lognormal(4.5, 0.7, N_ORDERS), 2)
order_amounts = np.clip(order_amounts, 20, 2000)
order_dates = pd.to_datetime(
 np.random.choice(pd.date_range("2022-01-01", "2024-01-01"), N_ORDERS)
).strftime("%Y-%m-%d")
installment_counts = np.random.choice([4, 6, 8], N_ORDERS, p=[0.60, 0.28, 0.12])
order_statuses = np.random.choice(
 ["completed", "active", "defaulted", "refunded"],
 N_ORDERS, p=[0.68, 0.18, 0.09, 0.05]
)

orders = pd.DataFrame({
 "order_id": order_ids,
 "customer_id": order_customer_ids,
 "merchant_id": order_merchant_ids,
 "order_amount": order_amounts,
 "order_date": order_dates,
 "installment_count": installment_counts,
 "installment_amount": np.round(order_amounts / installment_counts, 2),
 "status": order_statuses,
 "platform": np.random.choice(["web", "mobile_ios", "mobile_android"], N_ORDERS, p=[0.40, 0.33, 0.27])
})

# --- Payments (installment-level) ---
payment_rows = []
for _, order in orders.iterrows():
 n = order["installment_count"]
 base_date = pd.to_datetime(order["order_date"])
 for i in range(1, n + 1):
 due_date = base_date + pd.DateOffset(weeks=2 * i)
 if order["status"] == "completed":
 pay_status = "paid"
 paid_date = due_date + pd.Timedelta(days=int(np.random.choice([-2, 0, 1, 3], p=[0.1, 0.6, 0.2, 0.1])))
 elif order["status"] == "defaulted":
 pay_status = np.random.choice(["paid", "missed"], p=[0.35, 0.65]) if i <= 2 else "missed"
 paid_date = due_date if pay_status == "paid" else None
 elif order["status"] == "refunded":
 pay_status = "refunded" if i == 1 else "cancelled"
 paid_date = due_date if i == 1 else None
 else: # active
 pay_status = "paid" if i <= 2 else np.random.choice(["paid", "pending"], p=[0.5, 0.5])
 paid_date = due_date if pay_status == "paid" else None

 payment_rows.append({
 "payment_id": f"PAY{len(payment_rows)+1:08d}",
 "order_id": order["order_id"],
 "installment_number": i,
 "amount": order["installment_amount"],
 "due_date": due_date.strftime("%Y-%m-%d"),
 "paid_date": pd.Timestamp(paid_date).strftime("%Y-%m-%d") if paid_date else None,
 "status": pay_status,
 "late_fee": round(np.random.uniform(5, 25), 2) if pay_status == "missed" else 0.0
 })

payments = pd.DataFrame(payment_rows)

# --- Save to SQLite ---
db_path = os.path.join(os.path.dirname(__file__), "bnpl_data.db")
conn = sqlite3.connect(db_path)

customers.to_sql("customers", conn, if_exists="replace", index=False)
merchants.to_sql("merchants", conn, if_exists="replace", index=False)
orders.to_sql("orders", conn, if_exists="replace", index=False)
payments.to_sql("payments", conn, if_exists="replace", index=False)

conn.close()

# --- Also export CSVs ---
csv_dir = os.path.dirname(__file__)
customers.to_csv(f"{csv_dir}/customers.csv", index=False)
merchants.to_csv(f"{csv_dir}/merchants.csv", index=False)
orders.to_csv(f"{csv_dir}/orders.csv", index=False)
payments.to_csv(f"{csv_dir}/payments.csv", index=False)

print(f" Dataset generated successfully!")
print(f" Customers : {len(customers):,}")
print(f" Merchants : {len(merchants):,}")
print(f" Orders : {len(orders):,}")
print(f" Payments : {len(payments):,}")
print(f" DB saved : {db_path}")
