# Retail Sales & Inventory Intelligence System

An end-to-end, modular Python data engineering and business analytics application for multi-store retail operations. Built with **NumPy, Pandas, Matplotlib, Seaborn, Streamlit, and Pytest**, it transforms raw transaction and interval-based inventory data into executive KPIs, automated reports, stock-out risk alerts, and an interactive dashboard.

---

## Business Problem

Retailers lose margin and working capital on two fronts:
1. **Stock-outs** on fast-moving SKUs cause immediate lost sales.
2. **Overstock & Dead Stock** tie up cash and shelf space, eventually forcing below-cost clearance markdowns.

This system connects daily point-of-sale transactions with store-level SKU stock snapshots across **40 storefronts** and **2,326 SKUs** (`328` days: `2025-06-01` to `2026-04-24`) to quantify revenue, profitability, turnover, movement velocity, and replenishment priorities.

---

## Architecture

```mermaid
flowchart LR
    RAW["data/raw/<br/>(Immutable CSVs)"] --> LOADER["src/data_loader.py<br/>Schema Validation"]
    LOADER --> CLEANER["src/data_cleaner.py<br/>Cleaning, SCD Dates & 1:1 Outer Merge"]
    CLEANER --> PROC["data/processed/<br/>Cleaned & Summary CSVs"]
    PROC --> ANALYTICS["src/metrics.py<br/>src/sales_analysis.py<br/>src/inventory_analysis.py"]
    ANALYTICS --> VIZ["src/visualization.py"]
    VIZ --> REPORTS["reports/<br/>PNG Charts, CSV Action Lists & MD Report"]
    ANALYTICS --> APP["app.py<br/>Streamlit Interactive Dashboard"]
    VIZ --> APP
    TESTS["tests/<br/>Pytest Suite (14 tests)"] -. validates .-> LOADER
    TESTS -. validates .-> CLEANER
    TESTS -. validates .-> ANALYTICS
    TESTS -. validates .-> VIZ
```

### Project Structure

```text
retail_intelligence/
├── data/
│   ├── raw/                  # Untouched source CSVs (gitignored)
│   └── processed/            # Cleaned & merged CSV outputs (gitignored)
├── notebooks/
│   ├── 01_data_inspection.py
│   └── 02_exploratory_analysis.py
├── src/
│   ├── __init__.py
│   ├── data_loader.py        # Path config & strict schema validation
│   ├── data_cleaner.py       # Type casting, 9999-12-31 SCD handling, anomaly flags, 1:1 outer merge
│   ├── metrics.py            # Zero-safe KPI formulas & ExecutiveKPIs scorecard
│   ├── sales_analysis.py     # Trends, store/category rankings, ABC Pareto tiers
│   ├── inventory_analysis.py # Turnover, velocity tiers, stock-out risk, COGS-fallback reorder logic
│   └── visualization.py      # Reusable Matplotlib/Seaborn Figure builders & report exporter
├── tests/
│   ├── test_data_loader.py
│   ├── test_data_cleaner.py
│   ├── test_metrics_and_analytics.py
│   └── test_visualization.py
├── reports/                  # Generated PNG charts, CSV action lists, and MD report
├── app.py                    # Streamlit dashboard UI
├── requirements.txt
├── PROJECT_PROGRESS.md
└── README.md
```

---

## Dataset

- **Source:** [Mendeley Data — Retail Transactions and Stocks Data](https://data.mendeley.com/) (DOI: `10.17632/27x8mjm8k4.1`, License: CC BY 4.0)
- **Files:**
  - `retail_sales_ml_apl.csv` (`125,751` rows × `17` columns)
  - `retail_inventory_ml_apl.csv` (`284,755` rows × `18` columns)

Place both original CSV files into `data/raw/` without modifying them.

---

## Installation & Usage

Tested on **Python 3.14.7** (`numpy 2.5.5`, `pandas 3.1.2`, `matplotlib 3.11.2`, `seaborn 0.13.2`, `streamlit 1.68.0`, `pytest 9.2.0`).

### 1. Clone & Set Up Virtual Environment (Windows PowerShell)

```powershell
git clone https://github.com/NatarajanR717/retail_intelligence.git
cd retail_intelligence
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Run Phase 2 Data Engineering Pipeline

Validates, cleans, flags anomalies, merges Store × SKU data, and writes cleaned outputs to `data/processed/`:

```powershell
.\.venv\Scripts\python.exe -m src.data_cleaner
```

### 3. Generate Charts & Business Reports

Generates 9 PNG charts, top-50 reorder/dead-stock CSVs, and `reports/business_performance_report.md`:

```powershell
.\.venv\Scripts\python.exe -m src.visualization
```

### 4. Launch the Interactive Streamlit Dashboard

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### 5. Run the Unit Test Suite

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Key Business Insights (Verified on Full Dataset)

- **Executive Scale:** **$10,482,110.25** net revenue (**$11.22M** gross sales minus **$733.6K** returns across **131,120** transactions), **$4,634,359.15** gross profit (**44.21%** margin), **$79.94** avg transaction value, and **5.96%** return rate.
- **Seasonality & Return Spikes:** Sales peak in **August 2025** ($1.54M, back-to-school) and **December 2025** ($1.79M, holiday peak), while **January 2026** sees the highest return rate (**9.81%**). **Saturday** averages **$61,558/day** (~3× Monday).
- **Division Concentration:** **Scholar Footwear** drives **70.01%** of net revenue ($7.34M, **46.11%** margin, **4.20x** active-stock turnover), compared to **Femme Footwear** (25.87%, **39.57%** margin, **2.75x** turnover) and **Junior Apparel** (4.12%).
- **Pricing & Margin Erosion:** `Full Price` (84.87% of revenue) earns **48.28%** margin and `Promo` earns **26.69%**, whereas `Markdown Tier 2` (**-12.96%**) and `Clearance` (**-78.59%**) sell below COGS.
- **Inventory Health & Actionable Capital:**
  - **2,806** active Store × SKU pairs require immediate replenishment (**3,035** units, **$160,713.61** estimated cost).
  - **7,742** positive-stock Store × SKU pairs with zero sales history tie up **$710,089.92** in dead-stock cost.

---

## Visual Reports

### Monthly Net Revenue & Gross Profit Trend
![Monthly Sales Trend](reports/01_monthly_sales_trend.png)

### Gross Margin % by Sales Type
![Sales Type Margins](reports/05_sales_type_margins.png)

### Inventory Health & Division Turnover
![Inventory Health and Turnover](reports/08_inventory_health_turnover.png)

### Active Assortment Stock-Out Risk
![Stockout Risk](reports/09_stockout_risk.png)

---

## Project Limitations & Data Caveats

- **No Customer Identifiers:** The dataset lacks customer IDs or demographics, so customer retention, cohort LTV, and segmentation are intentionally omitted rather than fabricated.
- **Partial Final Month:** Data ends on `2026-04-24` (`24` active days in April 2026), making unadjusted April month-over-month comparisons appear artificially lower.
- **Empty Return Reasons:** `Reason of Return` is 100% null across all `125,751` sales rows despite `7,491` flagged return transactions.
- **SCD Type 2 Inventory Snapshots & ERP Anomalies:** Inventory uses `9999-12-31` for active records, includes `1,380` negative on-hand rows and `8,026` negative cost rows (mostly `Qty on hand == 0` accounting adjustments), and stores `0.0` unit cost on out-of-stock rows (mitigated via historical unit COGS fallback in reorder budgeting).
