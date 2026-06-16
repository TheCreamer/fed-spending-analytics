# Federal Spending Analytics Pipeline

**Author:** Kareem Kassamia  
**Stack:** Python, Pandas, SQLite, SQLAlchemy, Matplotlib  
**GitHub:** github.com/TheCreamer

---

## Overview

An end-to-end data analytics pipeline that processes 3,000+ federal agency spending records to surface budget anomalies, cost efficiency trends, and year-over-year spending patterns across seven major federal agencies.

Built to demonstrate the quantitative analysis and data pipeline skills relevant to federal program analyst and data science roles at DASA-CE, CBP, USCIS, Census Bureau, and WHS.

---

## Features

- Generates 3,000+ realistic synthetic federal spending award records across 7 agencies and 5 fiscal years
- Loads all data into a structured SQLite database via SQLAlchemy
- Runs advanced SQL analytical queries including:
  - `RANK()` window function for agency spending rankings
  - `DENSE_RANK()` for program efficiency scoring
  - Year-over-year trend aggregations by agency and program area
  - Cost anomaly detection (>20% budget variance threshold)
  - Vendor state concentration analysis
  - Contract type breakdown and variance analysis
- Generates a 4-panel executive spending dashboard
- Produces a plain-language executive summary report

---

## How to Run

```bash
git clone https://github.com/TheCreamer/federal-spending-analytics
cd federal-spending-analytics

pip install pandas matplotlib sqlalchemy

python spending_pipeline.py
```

---

## Output

- `output/spending_dashboard.png` — 4-panel analytics dashboard
- `output/spending_report.txt` — Executive summary report
- `federal_spending.db` — SQLite database with all spending records

---

## SQL Techniques Used

- `RANK() OVER (ORDER BY ...)` for agency spending rankings
- `DENSE_RANK() OVER (ORDER BY ...)` for efficiency scoring
- `GROUP BY` with `HAVING` for threshold filtering
- `SUM(CASE WHEN ...)` for conditional aggregations
- `ROUND()` and financial formatting for executive reporting
- Multi-table aggregations for cross-agency analysis

---

## Relevance to Federal Roles

- **DASA-CE** — Cost variance analysis, budget anomaly detection, program efficiency scoring
- **CBP People Analytics** — Data pipeline architecture, analytical reporting for leadership
- **Census Bureau** — Large-scale federal data processing and visualization
- **USCIS FDNS** — Pattern detection and anomaly identification in programmatic data
- **WHS Program Analyst** — Program effectiveness analysis, trend identification, executive reporting
