# Project Progress — Retail Sales & Inventory Intelligence System

## Current Status
- **Active Phase:** Phase 2 — Data Engineering (Step 2.1: `src/data_loader.py`)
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

## Phase 2: Data Engineering — IN PROGRESS

### Requirements
- Modular CSV loading with path configuration and schema validation (`src/data_loader.py`).
- Data type conversion, missing value handling, duplicate checks, invalid/anomaly detection, and validation (`src/data_cleaner.py`).
- Dataset merging (sales + active/time-matched inventory) and saving cleaned datasets to `data/processed/`.

### Completed Tasks
- [x] Built `src/__init__.py` and `src/data_loader.py` with `DataPaths` configuration, safe CSV loading, and required-column schema validation.

### Pending Tasks
- [ ] Build `src/data_cleaner.py` (type casting, `9999-12-31` handling, anomaly flags, validation).
- [ ] Merge/align sales and inventory datasets and save cleaned outputs to `data/processed/`.

### Files Created or Modified
- `.gitignore` (created — excludes `data/raw/*.csv`, `data/processed/*`, `.venv/`, `__pycache__/`)
- `src/__init__.py` (created)
- `src/data_loader.py` (created)

### Issues Identified
- None yet in Phase 2 code.

### Concepts I Learned
- Designing reusable data ingestion with schema validation, `@dataclass(frozen=True)`, and explicit exceptions (`FileNotFoundError`, `ValueError`).

### Tests Performed
- Verified `load_sales_data()` `(125,751, 17)`, `load_inventory_data()` `(284,755, 18)`, missing-file `FileNotFoundError`, and missing-column `ValueError` via `.venv\Scripts\python.exe`.
