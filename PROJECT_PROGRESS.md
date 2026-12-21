# Project Progress — Retail Sales & Inventory Intelligence System

## Current Status
- **Active Phase:** Phase 8 — GitHub Portfolio — COMPLETED (All 8 Phases Done!)
- **Dataset:** Mendeley Data — *Retail Transactions and Stocks Data* (DOI: `10.17632/27x8mjm8k4.1`)

---

## Phase 1: Business Requirements and Dataset Understanding — COMPLETED

### Requirements
- Understand the retail business use case (sales performance + inventory intelligence).
- Download and place raw public datasets inside `data/raw/` without modifying them.
- Set up isolated Python environment (`.venv`) with core data libraries (`numpy`, `pandas`, `matplotlib`).
- Inspect every column, data type, primary key, and table relationship.
- Identify missing values, duplicate records, and data quality issues.
- Document findings before designing the Phase 2 pipeline.

### Completed Tasks
- [x] Inspected empty workspace (`c:\repo\retail_intelligence`) and checked environment (`Python 3.14.7` via `py`, `Git 2.47.0`).
- [x] Reviewed and approved 8-phase project plan and modular architecture.
- [x] Initialized project folder structure (`data/raw/`, `data/processed/`, `notebooks/`, `src/`, `tests/`, `reports/`).
- [x] Created `PROJECT_PROGRESS.md`.
- [x] Placed raw datasets (`retail_sales_ml_apl.csv`, `retail_inventory_ml_apl.csv`) in `data/raw/`.
- [x] Created `.venv` and installed `numpy` (2.5.5), `pandas` (3.1.2), and `matplotlib` (3.11.2).
- [x] Created and executed `notebooks/01_data_inspection.py` to inspect shape, dtypes, nulls, duplicates, unique counts, numeric distributions, and date ranges.
- [x] Verified candidate primary keys / grain and anomaly breakdown across both tables.

### Pending Tasks
- None (Phase 1 verified and signed off).

### Files Created or Modified
- `data/raw/`, `data/processed/`, `notebooks/`, `src/`, `tests/`, `reports/` (directories created)
- `PROJECT_PROGRESS.md` (created & updated)
- `notebooks/01_data_inspection.py` (created & executed)

### Issues Identified
- `python` command currently points to the Windows Store alias; use `py` launcher or `.venv\Scripts\python.exe`.
- `Reason of Return` in sales (`retail_sales_ml_apl.csv`) is 100% null (`125,751 / 125,751`) despite `7,491` rows (`5.96%`) having `Is Return == 1`.
- All `7,491` negative `Qty Sold` / `Sales Amount` rows correspond 1-to-1 with `Is Return == 1`; `2` rows have `Qty Sold == 0`.
- Sales composite key is `(Transaction Date, Store, Product No, Sales Type, Is Return)` (0 duplicates); `(Transaction Date, Store, Product No)` alone has `1,823` multi-type/return collisions.
- Inventory composite key is `(Start Date, Store, Product No)` (0 duplicates across 284,755 rows).
- Inventory `End Date` uses `9999-12-31` (`22,701` rows) as an open-ended / currently-active SCD Type 2 sentinel value.
- Inventory anomalies: `1,380` rows have `Qty on hand < 0`, `13,869` rows have `Qty on hand == 0` (and `Stock Unit Selling Price == 0`), and `25` rows have `Stock Unit Cost Price < 0`.
- `Product No` (`2,326` unique) maps 1-to-1 to `Product Description` (`max 1` per `Product No`), whereas `2` `Product No`s can share a description (`2,313` unique descriptions).

### Concepts I Learned
- Why raw data must remain immutable in `data/raw/`.
- Why `src/` business logic is separated from UI (`app.py`) and exploration (`notebooks/`).
- How `pathlib.Path`, `low_memory=False`, `pd.to_datetime(..., errors="coerce")`, and reusable inspection functions prevent silent bugs in Pandas pipelines.
- Built-in Python exception categories (File/Encoding, Value/Type, Lookup, Pandas `pd.errors.*`) and why specific `except` blocks matter.
- Composite primary keys (table grain), SCD Type 2 sentinel dates (`9999-12-31`), and return-driven negative amounts.

### Tests Performed
- Executed `notebooks/01_data_inspection.py` via `.venv\Scripts\python.exe` (exit code 0; inspected all 125,751 sales rows and 284,755 inventory rows).
- Verified composite primary keys, `Is Return` vs negative values crosstab, `End Date == 9999-12-31` count, and inventory negative/zero counts.

---

## Phase 2: Data Engineering — COMPLETED

### Requirements
- Modular CSV loading with path configuration and schema validation (`src/data_loader.py`).
- Data type conversion, missing value handling, duplicate checks, invalid/anomaly detection, and validation (`src/data_cleaner.py`).
- Dataset merging (sales + active/time-matched inventory) and saving cleaned datasets to `data/processed/`.

### Completed Tasks
- [x] Created `.gitignore` to exclude raw/processed datasets, `.venv/`, and `__pycache__/`, and removed raw CSVs & `__pycache__` from commit `97b513a` (`origin/master`).
- [x] Built `src/__init__.py` and `src/data_loader.py` with `DataPaths` configuration, safe CSV loading, and required-column schema validation.
- [x] Built `src/data_cleaner.py` with type casting, `Reason of Return` empty-column drop, SCD Type 2 `9999-12-31` handling, composite-key deduplication, anomaly flagging, and post-clean null validation.
- [x] Implemented `extract_current_inventory()`, `build_store_product_summary()` (1:1 outer merge across 58,461 Store x Product pairs), `save_processed_datasets()`, and `run_phase2_pipeline()`.
- [x] Generated and verified `sales_cleaned.csv`, `inventory_cleaned.csv`, `current_inventory.csv`, and `store_product_summary.csv` inside `data/processed/`.

### Pending Tasks
- None (Phase 2 verified and signed off).

### Files Created or Modified
- `.gitignore` (created — excludes `data/raw/*.csv`, `data/processed/*.csv`, `*.parquet`, `.venv/`, `__pycache__/`)
- `src/__init__.py` (created)
- `src/data_loader.py` (created)
- `src/data_cleaner.py` (created & extended with Step 2.3 merge/save pipeline)
- `data/processed/sales_cleaned.csv` (generated, gitignored)
- `data/processed/inventory_cleaned.csv` (generated, gitignored)
- `data/processed/current_inventory.csv` (generated, gitignored)
- `data/processed/store_product_summary.csv` (generated, gitignored)

### Issues Identified
- Git commit `62f933b` (earlier parent commit already pushed to `origin/master`) still exists in git history; current `HEAD` (`97b513a`) and future commits no longer track raw CSVs or `__pycache__`.
- Inventory negative cost anomaly discovered via cleaning flags: `8,026` rows have negative `Cost of Stocks` or `Stock Unit Cost Price` (`6,625` occur when `Qty on hand == 0`, `1,376` when `Qty on hand < 0`, and `21` when `Qty on hand > 0`).
- Store x Product overlap analysis: `14,687` pairs have both sales & active stock, `35,760` have sales history without an active `9999-12-31` stock record, and `8,014` have active stock with zero sales (dead-stock candidates).

### Concepts I Learned
- Why `.gitignore` alone does not untrack already-committed files (`git rm --cached` is required without deleting local files).
- Handling SCD Type 2 `9999-12-31` sentinel dates cleanly (`is_current_stock`, `End Date` -> `NaT`, `effective_end_date` -> snapshot cutoff).
- Flagging anomalies (`has_negative_stock`, `has_negative_cost`, `is_zero_qty_sale`) instead of silently dropping real business/ERP records.
- Why `outer` join + `validate="one_to_one"` + `combine_first` prevents silent loss of dead-stock items and avoids Cartesian row explosion.

### Tests Performed
- Verified `load_sales_data()` `(125,751, 17)`, `load_inventory_data()` `(284,755, 18)`, missing-file `FileNotFoundError`, and missing-column `ValueError` via `.venv\Scripts\python.exe`.
- Executed `clean_sales_data()` and `clean_inventory_data()` on full raw datasets: `0` duplicates removed, `duration_days` bounded `[1, 328]`, `7,491` returns preserved, `0` invalid return signs, `22,701` active stock rows flagged.
- Executed `python -m src.data_cleaner`: generated all 4 processed CSVs (`sales_cleaned.csv`, `inventory_cleaned.csv`, `current_inventory.csv`, `store_product_summary.csv`) and confirmed `.gitignore` keeps them out of `git status`.
- Verified data conservation post-merge: `Sales revenue diff = 0.0`, `Sales qty diff = 0.0`, `Current stock diff = 0`.

---

## Phase 3: Exploratory Data Analysis (EDA) — COMPLETED

### Requirements
- Statistical analysis with NumPy and Pandas.
- Pandas `groupby` and aggregation across time, product hierarchy, and stores.
- Monthly/daily sales trends, top/bottom products, store performance, and inventory/dead-stock patterns.
- Check whether customer-level columns exist (note: dataset has no customer ID column; document this clearly).

### Completed Tasks
- [x] Built and executed `notebooks/02_exploratory_analysis.py` using `DataPaths`, NumPy distribution/outlier checks, and Pandas aggregations.
- [x] Analyzed monthly trends, day-of-week averages, product divisions/categories/SKUs, sales types, 40 stores, active stock health, and dead stock.
- [x] Documented customer behavior unavailability (no customer ID/demographic columns in dataset).

### Pending Tasks
- None (Phase 3 verified and signed off).

### Files Created or Modified
- `notebooks/02_exploratory_analysis.py` (created & executed)
- `PROJECT_PROGRESS.md` (updated)

### Issues Identified
- `2026-04` is a partial month (`24` active days through `2026-04-24`), making raw MoM comparisons artificially negative (`-45.72%`).
- `Markdown Tier 2` (`-12.96%` margin) and `Clearance` (`-78.59%` margin) generate negative gross profit (selling below COGS).
- `8,014` active Store x SKU pairs (`13,486` units, `$707,591.13` cost) have zero sales history (dead stock).
- `13.68%` of active Store x SKU records are either negative (`321`) or zero (`2,784`) stock on hand.
- Customer behavior analysis is unsupported due to missing customer ID columns.

### Concepts I Learned
- Using NumPy (`np.mean`, `np.median`, `np.std`, `np.percentile`, `np.where`) for skewness, IQR outlier detection, and zero-safe percentages.
- Two-stage daily-to-weekday aggregation (first daily totals, then average by weekday) to compute true average daily revenue.
- Identifying partial-month distortion (`active_days`) and below-cost markdown erosion.

### Tests Performed
- Executed `notebooks/02_exploratory_analysis.py` via `.venv\Scripts\python.exe` (exit code 0).

---

## Phase 4: Business Analytics — COMPLETED

### Requirements
- Implement modular KPI & analytics layer in `src/metrics.py`, `src/sales_analysis.py`, and `src/inventory_analysis.py`.
- Compute revenue, gross profit & margin (valid because COGS is present), AOV / avg transaction value, MoM growth, product ranking, inventory turnover, fast/slow movers, stock-out risk, and reorder recommendations.

### Completed Tasks
- [x] Step 4.1: Built `src/metrics.py` (`ExecutiveKPIs`, `safe_divide`, margin/return/ATV/MoM/turnover/days-of-inventory formulas, and `compute_executive_kpis`).
- [x] Step 4.2: Built `src/sales_analysis.py` (monthly/daily/weekday trends, hierarchy/category breakdown, store ranking, sales type mix, and ABC Pareto product ranking).
- [x] Step 4.3: Built `src/inventory_analysis.py` (stock health buckets, division/store turnover, Fast/Moderate/Slow movement classification, stock-out risk, reorder recommendations with COGS fallback, and dead-stock ranking).

### Pending Tasks
- None (Phase 4 verified and signed off; uncommitted locally per user instruction).

### Files Created or Modified
- `src/metrics.py` (created)
- `src/sales_analysis.py` (created)
- `src/inventory_analysis.py` (created)
- `PROJECT_PROGRESS.md` (updated)

### Issues Identified
- `is_partial_month` detected 3 partial/closed-holiday months: `2025-11` (`29/30` days), `2025-12` (`30/31` days), and `2026-04` (`24/30` days).
- All `2,566` active out-of-stock items with sales demand store `stock_unit_cost_price == 0.0` in raw inventory; fixed reorder cost estimation by falling back to historical unit COGS (`total_cogs / total_qty_sold`), raising estimated reorder budget from `$9,925.95` to `$160,713.61`.

### Concepts I Learned
- Cost-to-cost Inventory Turnover (`Annualized COGS / Avg Inventory Cost`) and time-weighted average stock cost.
- Parameterizing a shared `_aggregate_sales_performance(sales_df, group_cols)` helper to eliminate duplication across store, category, sales type, and SKU aggregations.
- ABC Pareto revenue tiering (`np.select` on cumulative revenue share) and 7-day rolling revenue average.
- Restricting reorder recommendations to active assortment (`has_active_stock_record == True`) and cross-table COGS fallback when out-of-stock inventory rows store `0.0` unit cost.

### Tests Performed
- Executed `compute_executive_kpis()` on cleaned datasets: `net_revenue=$10,482,110.25`, `gross_margin=44.21%`, `annualized_inventory_turnover=2.65x`, `days_of_inventory=137.7`, and verified `safe_divide(100, 0, default=-1.0) == -1.0`.
- Verified all `src/sales_analysis.py` functions on `sales_cleaned.csv`: `is_partial_month` flags, Division & Sales Type shares, ABC tier split (`A=928`, `B=601`, `C=797`), 40 stores ranked, 326 daily rows, 7 weekday rows, and `ValueError` on invalid hierarchy level.
- Verified all `src/inventory_analysis.py` functions: stock health buckets (`22,701` active pairs), division turnover (`Scholar Footwear=4.20x`, `Junior Apparel=3.08x`, `Femme Footwear=2.75x`), movement classes (`584` Fast, `1,171` Moderate, `571` Slow), reorder recommendations (`2,806` Store x SKU items, `3,035` units, `$160,713.61` est. cost), and top dead-stock items.

---

## Phase 5: Data Visualization — COMPLETED

### Requirements
- Install `seaborn` alongside `matplotlib`.
- Build `src/visualization.py` with clean, reusable chart builders (line charts, bar charts, histograms, appropriate pie/donut charts, inventory health & risk charts).
- Generate and save business report charts inside `reports/`.

### Completed Tasks
- [x] Installed `seaborn` (`0.13.2`) inside `.venv`.
- [x] Built `src/visualization.py` with 9 reusable `Figure`-returning chart builders (`plot_monthly_sales_trend`, `plot_daily_sales_trend`, `plot_top_categories_bar`, `plot_store_performance_bar`, `plot_sales_type_margin_bar`, `plot_sale_amount_histogram`, `plot_division_revenue_donut`, `plot_inventory_health_and_turnover`, `plot_stockout_risk_bar`).
- [x] Built `generate_business_report_files()` and executed `python -m src.visualization` to generate 9 PNG charts, 2 top-50 CSV action lists, and `business_performance_report.md` inside `reports/`.

### Pending Tasks
- None (Phase 5 verified and signed off; uncommitted locally).

### Files Created or Modified
- `src/visualization.py` (created)
- `reports/01_monthly_sales_trend.png` .. `reports/09_stockout_risk.png` (generated)
- `reports/top_50_reorder_recommendations.csv`, `reports/top_50_dead_stock.csv` (generated)
- `reports/business_performance_report.md` (generated)
- `PROJECT_PROGRESS.md` (updated)

### Issues Identified
- None (visually verified `01_monthly_sales_trend.png`, `08_inventory_health_turnover.png`, and `business_performance_report.md` for clean layout and exact metrics).

### Concepts I Learned
- Object-oriented Matplotlib (`fig, ax = plt.subplots()`) returning `Figure` objects so the same chart functions work for both batch PNG export and Streamlit `st.pyplot(fig)`.
- Shared `_style_axes` and `_currency_formatter` helpers to keep consistent branding without duplicated styling code.
- Choosing chart types intentionally (donut chart only for 3 divisions, horizontal bars for long category labels, 99th-percentile clipping on right-skewed histograms).

### Tests Performed
- Executed `python -m src.visualization` via `.venv\Scripts\python.exe` (exit code 0; generated all 12 files in `reports/`).
- Inspected generated PNGs and `business_performance_report.md` directly.

---

## Phase 6: Streamlit Dashboard — COMPLETED

### Requirements
- Install `streamlit` in `.venv`.
- Build `app.py` with KPI cards, Date/Store/Product filters, Sales Dashboard tab, Inventory Dashboard tab, and downloadable CSV/Markdown reports.
- Keep all analytics & chart logic inside `src/` (`app.py` acts strictly as the UI layer).

### Completed Tasks
- [x] Installed `streamlit` (`1.68.0`) inside `.venv`.
- [x] Built `app.py` with `@st.cache_data` loading, 6 interactive sidebar filters (Date Range, Stores, Divisions, dynamically narrowed Categories, Sales Types, Product Search), 5 Executive KPI cards, Sales Dashboard tab, Inventory Dashboard tab (with interactive reorder threshold & target cover sliders), and 5 downloadable CSV/Markdown reports.
- [x] Fixed `use_container_width=True` -> `width="stretch"` deprecation for Streamlit 1.68 compatibility.
- [x] Verified both default render and interactive `STR-1006` store filtering via `streamlit.testing.v1.AppTest`.

### Pending Tasks
- None (Phase 6 verified and signed off; uncommitted locally).

### Files Created or Modified
- `app.py` (created)
- `PROJECT_PROGRESS.md` (updated)

### Issues Identified
- `streamlit` 1.68 deprecated `use_container_width=True` in `st.dataframe`; replaced with `width="stretch"` and confirmed zero deprecation warnings.

### Concepts I Learned
- Why `@st.cache_data` is critical in Streamlit (prevents reloading 140 MB CSVs on every widget interaction).
- Clean UI-vs-Logic separation: `app.py` delegates all math and Matplotlib chart generation to `src/` modules.
- Closing figures (`plt.close(fig)`) immediately after `st.pyplot(fig)` to prevent memory leaks.
- Headless verification with `streamlit.testing.v1.AppTest`.

### Tests Performed
- Executed `AppTest.from_file("app.py")` via `.venv\Scripts\python.exe`: `0` exceptions, `8` KPI metrics, `3` tabs, `4` dataframes, and `0` deprecation warnings.
- Verified interactive store filter `STR-1006` via `AppTest`: exact KPIs rendered (`Net Revenue=$485,561`, `46.5% GM`, `Transactions=6,165`, `Active Stock=900 units`).

---

## Phase 7: Testing and Quality — COMPLETED

### Requirements
- Install `pytest` in `.venv`.
- Write comprehensive unit & edge-case tests in `tests/` covering `data_loader.py`, `data_cleaner.py`, `metrics.py`, `sales_analysis.py`, `inventory_analysis.py`, and `visualization.py`.
- Verify edge-case handling, data validation, error handling, code quality/refactoring, and documentation.

### Completed Tasks
- [x] Installed `pytest` (`9.2.0`) inside `.venv`.
- [x] Built 4 self-contained unit test suites (`tests/test_data_loader.py`, `tests/test_data_cleaner.py`, `tests/test_metrics_and_analytics.py`, `tests/test_visualization.py`).
- [x] Verified all 14 tests pass (`14 passed in 8.56s`) covering schema checks, empty/header-only CSVs, return preservation, `9999-12-31` SCD dates, 1:1 outer merge conservation, zero-division safety, ABC tiering, COGS reorder fallback, and PNG chart export.

### Pending Tasks
- None (Phase 7 verified and signed off; uncommitted locally).

### Files Created or Modified
- `tests/test_data_loader.py` (created)
- `tests/test_data_cleaner.py` (created)
- `tests/test_metrics_and_analytics.py` (created)
- `tests/test_visualization.py` (created)
- `PROJECT_PROGRESS.md` (updated)

### Issues Identified
- Cleaned up a redundant `Sales_Type` helper key in `tests/test_data_cleaner.py` during review.

### Concepts I Learned
- Writing fast, isolated Pytest unit tests with synthetic DataFrames and `tmp_path` (no dependency on 100 MB raw files).
- Testing error paths explicitly using `pytest.raises(..., match=...)`.
- Using `pytest.approx` for safe floating-point comparisons.

### Tests Performed
- Executed `.\.venv\Scripts\python.exe -m pytest -v`: **14 passed in 8.56s** (0 failures, 0 skips).

---

## Phase 8: GitHub Portfolio — COMPLETED

### Requirements
- Create `requirements.txt` with verified dependencies.
- Build professional `README.md` with architecture diagram (Mermaid), installation instructions, chart previews from `reports/`, verified business insights, and project limitations.
- Prepare clean Git commit/push (once user approves).

### Completed Tasks
- [x] Created `requirements.txt` covering all core runtime and testing packages (`numpy`, `pandas`, `matplotlib`, `seaborn`, `streamlit`, `pytest`).
- [x] Created professional `README.md` with Mermaid architecture diagram, project structure, Windows PowerShell setup & run instructions, embedded report screenshots, verified business insights, and documented limitations.
- [x] Re-verified full `pytest -v` suite and `git status` across the finished workspace.

### Pending Tasks
- [ ] Optional: Stage, commit, and push Phases 3–8 files to `origin/master` when user confirms.

### Files Created or Modified
- `requirements.txt` (created)
- `README.md` (created)
- `PROJECT_PROGRESS.md` (updated)

### Issues Identified
- None.

### Concepts I Learned
- Writing a portfolio-ready `README.md` that connects business value, system architecture, reproducible setup, visual outputs, and honest data limitations.

### Tests Performed
- Re-verified `pytest -v` and `git status` after Phase 8 completion.
