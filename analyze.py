"""
BNPL Payment Analytics - Main Analysis Script
==============================================
Runs all 10 SQL queries against the SQLite database,
performs Python-level analysis, and exports visualizations.

Usage:
    python analysis/analyze.py
"""

import sqlite3
import os
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import warnings
warnings.filterwarnings("ignore")

# Paths
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH    = os.path.join(BASE_DIR, "data", "bnpl_data.db")
SQL_PATH   = os.path.join(BASE_DIR, "sql", "queries.sql")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Style
COLORS = {
    "primary":   "#6C5CE7",
    "secondary": "#00B894",
    "danger":    "#D63031",
    "warning":   "#FDCB6E",
    "dark":      "#2D3436",
    "light":     "#F8F9FA",
    "palette":   ["#6C5CE7","#00B894","#0984E3","#FDCB6E","#D63031","#E17055","#A29BFE"],
}

plt.rcParams.update({
    "font.family":        "DejaVu Sans",
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "axes.grid":          True,
    "grid.alpha":         0.3,
    "figure.dpi":         150,
})


def get_conn():
    return sqlite3.connect(DB_PATH)


def run_sql(query: str) -> pd.DataFrame:
    with get_conn() as conn:
        return pd.read_sql_query(query, conn)


# ==============================================================
# ANALYSIS FUNCTIONS
# ==============================================================

def plot_monthly_gmv():
    """Monthly GMV trend with order volume."""
    df = run_sql("""
        SELECT STRFTIME('%Y-%m', order_date) AS month,
               COUNT(order_id)              AS total_orders,
               ROUND(SUM(order_amount), 2)  AS gmv
        FROM orders
        GROUP BY month ORDER BY month
    """)

    fig, ax1 = plt.subplots(figsize=(12, 5))
    ax2 = ax1.twinx()

    ax1.fill_between(df["month"], df["gmv"], alpha=0.25, color=COLORS["primary"])
    ax1.plot(df["month"], df["gmv"], color=COLORS["primary"], lw=2.5, marker="o", ms=4)
    ax2.bar(df["month"], df["total_orders"], color=COLORS["secondary"], alpha=0.45, width=0.6)

    ax1.set_ylabel("GMV (USD)", color=COLORS["primary"], fontsize=11)
    ax2.set_ylabel("Order Count", color=COLORS["secondary"], fontsize=11)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    step = max(1, len(df) // 8)
    ax1.set_xticks(range(0, len(df), step))
    ax1.set_xticklabels(df["month"].iloc[::step], rotation=45, ha="right", fontsize=9)

    ax1.set_title("Monthly GMV & Order Volume", fontsize=14, fontweight="bold", pad=12)
    fig.tight_layout()
    path = os.path.join(OUTPUT_DIR, "01_monthly_gmv.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return df


def plot_default_rates_by_category():
    """Default rate per merchant category."""
    df = run_sql("""
        SELECT m.category,
               COUNT(o.order_id) AS orders,
               ROUND(SUM(o.order_amount), 2) AS gmv,
               ROUND(SUM(CASE WHEN o.status='defaulted' THEN 1 ELSE 0 END)*100.0
                     / COUNT(o.order_id), 2) AS default_rate_pct
        FROM merchants m
        JOIN orders o ON m.merchant_id = o.merchant_id
        GROUP BY m.category ORDER BY default_rate_pct DESC
    """)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    colors = [COLORS["danger"] if r > df["default_rate_pct"].median()
              else COLORS["secondary"] for r in df["default_rate_pct"]]
    axes[0].barh(df["category"], df["default_rate_pct"], color=colors)
    axes[0].set_xlabel("Default Rate (%)", fontsize=11)
    axes[0].set_title("Default Rate by Category", fontsize=13, fontweight="bold")
    for i, v in enumerate(df["default_rate_pct"]):
        axes[0].text(v + 0.1, i, f"{v}%", va="center", fontsize=9)

    axes[1].barh(df["category"], df["gmv"] / 1e6, color=COLORS["primary"], alpha=0.8)
    axes[1].set_xlabel("GMV ($ Million)", fontsize=11)
    axes[1].set_title("GMV by Category", fontsize=13, fontweight="bold")

    fig.tight_layout()
    path = os.path.join(OUTPUT_DIR, "02_category_risk_gmv.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return df


def plot_credit_band_analysis():
    """Customer distribution and default rates by credit score band."""
    df = run_sql("""
        SELECT
            CASE
                WHEN c.credit_score >= 750 THEN 'Prime (750+)'
                WHEN c.credit_score >= 670 THEN 'Near-Prime (670-749)'
                WHEN c.credit_score >= 580 THEN 'Subprime (580-669)'
                ELSE 'Deep Subprime (<580)'
            END AS credit_band,
            COUNT(DISTINCT c.customer_id) AS customers,
            ROUND(AVG(o.order_amount), 2) AS avg_order_value,
            ROUND(
                SUM(CASE WHEN o.status='defaulted' THEN 1 ELSE 0 END)*100.0
                / COUNT(o.order_id), 2
            ) AS default_rate_pct
        FROM customers c
        JOIN orders o ON c.customer_id = o.customer_id
        GROUP BY credit_band
        ORDER BY default_rate_pct
    """)

    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    bands = df["credit_band"].tolist()
    band_colors = [COLORS["secondary"], COLORS["primary"], COLORS["warning"], COLORS["danger"]]

    axes[0].bar(range(len(df)), df["customers"], color=band_colors)
    axes[0].set_xticks(range(len(df)))
    axes[0].set_xticklabels(bands, rotation=30, ha="right", fontsize=8)
    axes[0].set_title("Customer Count\nby Credit Band", fontsize=11, fontweight="bold")

    axes[1].bar(range(len(df)), df["avg_order_value"], color=band_colors)
    axes[1].set_xticks(range(len(df)))
    axes[1].set_xticklabels(bands, rotation=30, ha="right", fontsize=8)
    axes[1].set_title("Avg Order Value\nby Credit Band", fontsize=11, fontweight="bold")
    axes[1].yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    axes[2].bar(range(len(df)), df["default_rate_pct"], color=band_colors)
    axes[2].set_xticks(range(len(df)))
    axes[2].set_xticklabels(bands, rotation=30, ha="right", fontsize=8)
    axes[2].set_title("Default Rate\nby Credit Band", fontsize=11, fontweight="bold")
    for i, v in enumerate(df["default_rate_pct"]):
        axes[2].text(i, v + 0.1, f"{v}%", ha="center", fontsize=9, fontweight="bold")

    fig.tight_layout()
    path = os.path.join(OUTPUT_DIR, "03_credit_band_analysis.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return df


def plot_platform_breakdown():
    """Platform (web/mobile) comparison."""
    df = run_sql("""
        SELECT platform,
               COUNT(order_id) AS total_orders,
               ROUND(SUM(order_amount), 2) AS total_gmv,
               ROUND(AVG(order_amount), 2) AS avg_order_value,
               ROUND(SUM(CASE WHEN status='defaulted' THEN 1 ELSE 0 END)*100.0
                     / COUNT(order_id), 2) AS default_rate_pct
        FROM orders GROUP BY platform ORDER BY total_gmv DESC
    """)

    fig, axes = plt.subplots(1, 3, figsize=(13, 5))
    pcolors = [COLORS["primary"], COLORS["secondary"], COLORS["warning"]]

    for ax, col, title in zip(
        axes,
        ["total_gmv", "avg_order_value", "default_rate_pct"],
        ["Total GMV", "Avg Order Value", "Default Rate (%)"]
    ):
        bars = ax.bar(df["platform"], df[col], color=pcolors)
        ax.set_title(f"{title}\nby Platform", fontsize=11, fontweight="bold")
        if "gmv" in col or "value" in col:
            ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
        for bar in bars:
            h = bar.get_height()
            label = f"${h:,.0f}" if "rate" not in col else f"{h}%"
            ax.text(bar.get_x() + bar.get_width() / 2, h + h * 0.01,
                    label, ha="center", va="bottom", fontsize=9)

    fig.tight_layout()
    path = os.path.join(OUTPUT_DIR, "04_platform_breakdown.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return df


def plot_installment_miss_rate():
    """Miss rate per installment plan (4/6/8 weeks)."""
    df = run_sql("""
        SELECT o.installment_count,
               COUNT(p.payment_id) AS total_payments,
               SUM(CASE WHEN p.status='missed' THEN 1 ELSE 0 END) AS missed,
               ROUND(SUM(CASE WHEN p.status='missed' THEN 1 ELSE 0 END)*100.0
                     / COUNT(p.payment_id), 2) AS miss_rate_pct
        FROM orders o JOIN payments p ON o.order_id = p.order_id
        GROUP BY o.installment_count ORDER BY o.installment_count
    """)

    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(
        [f"{n}-installment" for n in df["installment_count"]],
        df["miss_rate_pct"],
        color=[COLORS["secondary"], COLORS["warning"], COLORS["danger"]]
    )
    ax.set_ylabel("Miss Rate (%)", fontsize=11)
    ax.set_title("Payment Miss Rate by Installment Plan", fontsize=13, fontweight="bold")
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.2,
                f"{h}%", ha="center", fontsize=11, fontweight="bold")

    fig.tight_layout()
    path = os.path.join(OUTPUT_DIR, "05_installment_miss_rate.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {os.path.basename(path)}")
    return df


def compute_summary_stats():
    """Print high-level KPI summary."""
    kpis = run_sql("""
        SELECT
            COUNT(DISTINCT o.order_id)                               AS total_orders,
            ROUND(SUM(o.order_amount), 2)                            AS total_gmv,
            ROUND(AVG(o.order_amount), 2)                            AS avg_order_value,
            COUNT(DISTINCT o.customer_id)                            AS active_customers,
            ROUND(SUM(CASE WHEN o.status='defaulted' THEN 1 ELSE 0 END)*100.0
                  / COUNT(o.order_id), 2)                            AS default_rate_pct,
            ROUND(SUM(CASE WHEN o.status='completed' THEN 1 ELSE 0 END)*100.0
                  / COUNT(o.order_id), 2)                            AS completion_rate_pct
        FROM orders o
    """)
    print("\n" + "="*50)
    print("  KEY PERFORMANCE INDICATORS")
    print("="*50)
    for col in kpis.columns:
        val = kpis[col].iloc[0]
        if "gmv" in col:
            print(f"  {col:<25} ${val:>12,.2f}")
        elif "rate" in col:
            print(f"  {col:<25} {val:>11.2f}%")
        else:
            print(f"  {col:<25} {val:>12,}")
    print("="*50 + "\n")
    return kpis


# ==============================================================
# MAIN
# ==============================================================

if __name__ == "__main__":
    print("\nRunning BNPL Payment Analytics...\n")

    if not os.path.exists(DB_PATH):
        print("Database not found. Run: python data/generate_data.py")
        sys.exit(1)

    compute_summary_stats()

    print("Generating visualizations...")
    plot_monthly_gmv()
    plot_default_rates_by_category()
    plot_credit_band_analysis()
    plot_platform_breakdown()
    plot_installment_miss_rate()

    print(f"\nAll outputs saved to: outputs/")
    print("Run SQL queries in: sql/queries.sql\n")
