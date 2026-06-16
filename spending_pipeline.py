"""
Federal Spending Analytics Pipeline
=====================================
Author : Kareem Kassamia
Stack  : Python, Pandas, SQLite, SQLAlchemy, Matplotlib

Simulates, processes, and analyzes federal agency spending data
to surface budget trends, cost anomalies, and programmatic insights.

Relevant to: DASA-CE Army Cost Analysis, CBP People Analytics,
             Census Bureau, USCIS FDNS, WHS Program Analyst roles.
"""

import pandas as pd
import sqlite3
import random
import os
from datetime import datetime, date
from sqlalchemy import create_engine, text
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

DB_PATH    = "federal_spending.db"
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
AGENCIES = {
    "DHS":    ["Cybersecurity", "Border Security", "Immigration", "Emergency Mgmt"],
    "DoD":    ["Personnel", "IT Systems", "Logistics", "R&D", "Facilities"],
    "HHS":    ["Public Health", "Medicare", "Research Grants", "Workforce"],
    "DOJ":    ["Law Enforcement", "Litigation", "Corrections", "Grants"],
    "DOC":    ["Census Operations", "NOAA", "Patent Office", "Trade Programs"],
    "VA":     ["Healthcare", "Benefits", "IT Modernization", "Facilities"],
    "Treasury": ["Tax Admin", "Financial Systems", "Debt Management", "Printing"]
}

CONTRACT_TYPES = ["Fixed Price", "Cost Plus", "Time & Materials", "IDIQ", "BPA"]
AWARD_TYPES    = ["Contract", "Grant", "Direct Payment", "Loan", "Other"]
FISCAL_YEARS   = [2021, 2022, 2023, 2024, 2025]


# ─────────────────────────────────────────────
# STEP 1 — GENERATE SYNTHETIC SPENDING DATA
# ─────────────────────────────────────────────
def generate_spending_data(n: int = 3000) -> pd.DataFrame:
    """Generate realistic synthetic federal spending records."""
    records = []
    for i in range(n):
        agency      = random.choice(list(AGENCIES.keys()))
        program     = random.choice(AGENCIES[agency])
        fy          = random.choice(FISCAL_YEARS)
        award_type  = random.choice(AWARD_TYPES)
        contract_type = random.choice(CONTRACT_TYPES) if award_type == "Contract" else None

        # Realistic budget amounts by agency
        base_amounts = {
            "DoD": (500_000, 50_000_000), "HHS": (100_000, 20_000_000),
            "DHS": (200_000, 15_000_000), "VA":  (50_000,  10_000_000),
            "DOJ": (100_000,  5_000_000), "DOC": (50_000,   3_000_000),
            "Treasury": (200_000, 8_000_000)
        }
        lo, hi       = base_amounts[agency]
        obligated    = round(random.uniform(lo, hi), 2)

        # Realistic over/under spend
        variance_pct = random.gauss(0, 0.08)   # centered near 0
        actual       = round(obligated * (1 + variance_pct), 2)
        variance     = round(actual - obligated, 2)

        is_anomaly = abs(variance_pct) > 0.20   # flag >20% variance

        records.append({
            "award_id"        : f"AWARD-{fy}-{i+1:05d}",
            "fiscal_year"     : fy,
            "agency"          : agency,
            "program_area"    : program,
            "award_type"      : award_type,
            "contract_type"   : contract_type or "N/A",
            "obligated_amount": obligated,
            "actual_amount"   : actual,
            "variance"        : variance,
            "variance_pct"    : round(variance_pct * 100, 2),
            "vendor_state"    : random.choice(["VA", "MD", "DC", "TX", "CA",
                                               "NY", "FL", "GA", "OH", "PA"]),
            "is_cost_anomaly" : int(is_anomaly),
            "quarter"         : random.randint(1, 4)
        })

    return pd.DataFrame(records)


# ─────────────────────────────────────────────
# STEP 2 — LOAD INTO SQLITE
# ─────────────────────────────────────────────
def load_to_db(df: pd.DataFrame) -> sqlite3.Connection:
    """Store spending data in SQLite via SQLAlchemy."""
    engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
    df.to_sql("spending", con=engine, if_exists="replace", index=False)
    print(f"[+] Loaded {len(df):,} spending records into '{DB_PATH}'")
    return sqlite3.connect(DB_PATH)


# ─────────────────────────────────────────────
# STEP 3 — ADVANCED SQL ANALYSIS
# ─────────────────────────────────────────────
def run_analysis_queries(conn: sqlite3.Connection) -> dict:
    """Run comprehensive SQL analytical queries on spending data."""
    results = {}

    # 3a — Agency spending summary with rankings
    results["agency_summary"] = pd.read_sql_query("""
        SELECT
            agency,
            COUNT(*)                          AS award_count,
            ROUND(SUM(obligated_amount)/1e6, 2) AS total_obligated_m,
            ROUND(SUM(actual_amount)/1e6, 2)    AS total_actual_m,
            ROUND(AVG(variance_pct), 2)         AS avg_variance_pct,
            SUM(is_cost_anomaly)                AS anomaly_count,
            RANK() OVER (ORDER BY SUM(obligated_amount) DESC) AS spend_rank
        FROM spending
        GROUP BY agency
        ORDER BY total_obligated_m DESC
    """, conn)

    # 3b — Cost anomaly detection (>20% variance)
    results["anomalies"] = pd.read_sql_query("""
        SELECT
            award_id, agency, program_area, fiscal_year,
            ROUND(obligated_amount/1e6, 4) AS obligated_m,
            ROUND(actual_amount/1e6, 4)    AS actual_m,
            ROUND(variance/1e6, 4)         AS variance_m,
            variance_pct,
            award_type
        FROM spending
        WHERE is_cost_anomaly = 1
        ORDER BY ABS(variance_pct) DESC
        LIMIT 20
    """, conn)

    # 3c — Year over year spending trend
    results["yoy_trend"] = pd.read_sql_query("""
        SELECT
            fiscal_year,
            agency,
            ROUND(SUM(obligated_amount)/1e6, 2) AS obligated_m,
            COUNT(*)                             AS awards,
            ROUND(AVG(variance_pct), 2)          AS avg_variance_pct
        FROM spending
        GROUP BY fiscal_year, agency
        ORDER BY fiscal_year, obligated_m DESC
    """, conn)

    # 3d — Program area cost efficiency (DENSE_RANK)
    results["program_efficiency"] = pd.read_sql_query("""
        SELECT
            program_area,
            agency,
            ROUND(AVG(variance_pct), 2)          AS avg_variance_pct,
            COUNT(*)                             AS award_count,
            SUM(is_cost_anomaly)                 AS anomalies,
            DENSE_RANK() OVER (ORDER BY AVG(ABS(variance_pct))) AS efficiency_rank
        FROM spending
        GROUP BY program_area, agency
        HAVING award_count >= 5
        ORDER BY efficiency_rank
    """, conn)

    # 3e — Vendor state analysis
    results["vendor_states"] = pd.read_sql_query("""
        SELECT
            vendor_state,
            COUNT(*)                            AS contracts,
            ROUND(SUM(obligated_amount)/1e6,2)  AS total_m,
            ROUND(AVG(variance_pct), 2)         AS avg_variance
        FROM spending
        GROUP BY vendor_state
        ORDER BY total_m DESC
    """, conn)

    # 3f — Contract type breakdown
    results["contract_types"] = pd.read_sql_query("""
        SELECT
            contract_type,
            award_type,
            COUNT(*)                            AS count,
            ROUND(SUM(obligated_amount)/1e6, 2) AS total_obligated_m,
            ROUND(AVG(variance_pct), 2)         AS avg_variance_pct,
            SUM(is_cost_anomaly)                AS anomalies
        FROM spending
        GROUP BY contract_type, award_type
        ORDER BY total_obligated_m DESC
    """, conn)

    return results


# ─────────────────────────────────────────────
# STEP 4 — VISUALIZATIONS
# ─────────────────────────────────────────────
def generate_visualizations(df: pd.DataFrame, results: dict) -> None:
    """Generate a 4-panel federal spending analytics dashboard."""
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle("Federal Spending Analytics Dashboard",
                 fontsize=16, fontweight="bold")

    # Chart 1 — Agency total spending
    ax1   = axes[0, 0]
    summ  = results["agency_summary"].sort_values("total_obligated_m", ascending=True)
    colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(summ)))
    ax1.barh(summ["agency"], summ["total_obligated_m"], color=colors)
    ax1.set_title("Total Obligated Spending by Agency ($M)", fontweight="bold")
    ax1.set_xlabel("Millions ($)")
    for i, v in enumerate(summ["total_obligated_m"]):
        ax1.text(v + 0.5, i, f"${v:.0f}M", va="center", fontsize=8)

    # Chart 2 — Year over year trend (DoD and DHS)
    ax2  = axes[0, 1]
    yoy  = results["yoy_trend"]
    for agency, color in [("DoD", "#1f77b4"), ("DHS", "#d62728"),
                          ("HHS", "#2ca02c"), ("VA", "#ff7f0e")]:
        subset = yoy[yoy["agency"] == agency].sort_values("fiscal_year")
        if not subset.empty:
            ax2.plot(subset["fiscal_year"], subset["obligated_m"],
                     marker="o", label=agency, color=color, linewidth=2)
    ax2.set_title("Year-over-Year Spending Trend ($M)", fontweight="bold")
    ax2.set_xlabel("Fiscal Year")
    ax2.set_ylabel("Obligated ($M)")
    ax2.legend(fontsize=8)
    ax2.grid(alpha=0.3)

    # Chart 3 — Cost anomalies by agency
    ax3   = axes[1, 0]
    anom  = results["agency_summary"].sort_values("anomaly_count", ascending=False)
    bar_c = ["#d62728" if a > 50 else "#ff7f0e" if a > 30 else "#1f77b4"
             for a in anom["anomaly_count"]]
    ax3.bar(anom["agency"], anom["anomaly_count"], color=bar_c)
    ax3.set_title("Cost Anomalies by Agency\n(>20% Budget Variance)",
                  fontweight="bold")
    ax3.set_ylabel("Anomaly Count")
    ax3.tick_params(axis="x", rotation=30)

    # Chart 4 — Variance distribution
    ax4 = axes[1, 1]
    ax4.hist(df["variance_pct"], bins=60, color="#1f77b4",
             alpha=0.7, edgecolor="white")
    ax4.axvline(x=0,   color="green",  linestyle="--",
                linewidth=2, label="Breakeven")
    ax4.axvline(x=20,  color="orange", linestyle="--",
                linewidth=1.5, label="+20% Threshold")
    ax4.axvline(x=-20, color="red",    linestyle="--",
                linewidth=1.5, label="-20% Threshold")
    ax4.set_title("Budget Variance Distribution (%)", fontweight="bold")
    ax4.set_xlabel("Variance (%)")
    ax4.set_ylabel("Frequency")
    ax4.legend(fontsize=8)

    plt.tight_layout()
    out = os.path.join(OUTPUT_DIR, "spending_dashboard.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[+] Dashboard saved → {out}")


# ─────────────────────────────────────────────
# STEP 5 — EXECUTIVE REPORT
# ─────────────────────────────────────────────
def generate_report(df: pd.DataFrame, results: dict) -> None:
    """Generate a plain-language executive spending report."""
    total_obligated = df["obligated_amount"].sum() / 1e9
    total_anomalies = df["is_cost_anomaly"].sum()
    anomaly_rate    = total_anomalies / len(df) * 100

    report = [
        "=" * 65,
        "   FEDERAL SPENDING ANALYTICS — EXECUTIVE SUMMARY REPORT",
        "=" * 65,
        f"   Generated  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"   Total Awards: {len(df):,}  |  "
        f"Total Obligated: ${total_obligated:.2f}B",
        f"   Cost Anomalies: {total_anomalies:,} ({anomaly_rate:.1f}% of awards)",
        "",
        "── AGENCY SPENDING RANKINGS ──────────────────────────────",
    ]
    for _, row in results["agency_summary"].iterrows():
        report.append(
            f"  Rank {int(row['spend_rank'])}  {row['agency']:<10s}  "
            f"${row['total_obligated_m']:>8,.1f}M  "
            f"Variance: {row['avg_variance_pct']:+.1f}%  "
            f"Anomalies: {int(row['anomaly_count'])}"
        )

    report += [
        "",
        "── TOP 10 COST ANOMALIES (>20% Variance) ─────────────────",
    ]
    for _, row in results["anomalies"].head(10).iterrows():
        direction = "OVER" if row["variance_pct"] > 0 else "UNDER"
        report.append(
            f"  {row['award_id']}  {row['agency']:<5s}  "
            f"{row['program_area']:<22s}  "
            f"{direction} by {abs(row['variance_pct']):.1f}%  "
            f"FY{int(row['fiscal_year'])}"
        )

    report += [
        "",
        "── MOST EFFICIENT PROGRAM AREAS (Low Variance) ───────────",
    ]
    for _, row in results["program_efficiency"].head(5).iterrows():
        report.append(
            f"  Rank {int(row['efficiency_rank'])}  "
            f"{row['program_area']:<25s}  ({row['agency']})  "
            f"Avg Variance: {row['avg_variance_pct']:+.2f}%"
        )

    report += ["", "=" * 65, "   END OF REPORT", "=" * 65]

    report_path = os.path.join(OUTPUT_DIR, "spending_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report))

    for line in report:
        print(line)
    print(f"\n[+] Report saved → {report_path}")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    print("\n[*] Federal Spending Analytics Pipeline")
    print("[*] Generating synthetic federal spending data...")
    df = generate_spending_data(3000)

    print("[*] Loading data into SQLite database...")
    conn = load_to_db(df)

    print("[*] Running SQL analysis queries...")
    results = run_analysis_queries(conn)

    print("[*] Generating visualizations...")
    generate_visualizations(df, results)

    print("[*] Writing executive report...")
    generate_report(df, results)

    conn.close()
    print("\n[+] Pipeline complete.")


if __name__ == "__main__":
    main()
