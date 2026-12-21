# Project Progress — Retail Sales & Inventory Intelligence System

## Current Status
- **Active Phase:** Phase 3 — Exploratory Data Analysis (Ready to start)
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

## Phase 3: Exploratory Data Analysis (EDA) — READY TO START

### Requirements
- Statistical analysis with NumPy and Pandas.
- Pandas `groupby` and aggregation across time, product hierarchy, and stores.
- Monthly/daily sales trends, top/bottom products, store performance, and inventory/dead-stock patterns.
- Check whether customer-level columns exist (note: dataset has no customer ID column; document this clearly).

### Completed Tasks
- Pending.

### Pending Tasks
- [ ] Build Phase 3 EDA script (`notebooks/02_exploratory_analysis.py`) and explore trends, distributions, store/category rankings, and inventory patterns.
- [ ] Document key Phase 3 insights in `PROJECT_PROGRESS.md`.

### Files Created or Modified
- Pending.

### Issues Identified
- Pending.

### Concepts I Learned
- Pending.

### Tests Performed
- Pending.
