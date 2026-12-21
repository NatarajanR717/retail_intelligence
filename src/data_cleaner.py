"""Data cleaning, standardization, and validation for retail datasets."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.data_loader import DataPaths, load_inventory_data, load_sales_data


OPEN_END_DATE_SENTINEL = "9999-12-31"

SALES_PRIMARY_KEY: tuple[str, ...] = (
    "Transaction Date",
    "Store",
    "Product No",
    "Sales Type",
    "Is Return",
)

INVENTORY_PRIMARY_KEY: tuple[str, ...] = (
    "Start Date",
    "Store",
    "Product No",
)

SALES_NUMERIC_COLUMNS: tuple[str, ...] = (
    "Qty Sold",
    "Sales Amount",
    "Cogs",
    "Number of Transactions",
)

INVENTORY_NUMERIC_COLUMNS: tuple[str, ...] = (
    "Qty on hand",
    "Stocks Selling Amount",
    "Cost of Stocks",
    "Stock Unit Selling Price",
    "Stock Unit Cost Price",
)


@dataclass(frozen=True)
class CleaningSummary:
    """Audit metrics produced while cleaning a dataset."""

    dataset_name: str
    input_rows: int
    output_rows: int
    duplicates_removed: int
    anomalies_flagged: dict[str, int]


def _strip_string_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim leading and trailing whitespace across all string/object columns."""
    string_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in string_cols:
        df[col] = df[col].str.strip()
    return df


def _parse_required_dates(
    series: pd.Series, column_name: str, dataset_name: str
) -> pd.Series:
    """Parse a date column and fail fast if any non-null value is unparseable."""
    parsed = pd.to_datetime(series, errors="coerce")
    invalid_mask = parsed.isna() & series.notna()
    if invalid_mask.any():
        invalid_count = int(invalid_mask.sum())
        raise ValueError(
            f"{dataset_name} has {invalid_count} invalid dates in '{column_name}'."
        )
    return parsed


def _coerce_numeric_columns(
    df: pd.DataFrame, columns: tuple[str, ...], dataset_name: str
) -> pd.DataFrame:
    """Convert numeric columns and reject corrupted non-numeric entries."""
    for col in columns:
        converted = pd.to_numeric(df[col], errors="coerce")
        invalid_mask = converted.isna() & df[col].notna()
        if invalid_mask.any():
            invalid_count = int(invalid_mask.sum())
            raise ValueError(
                f"{dataset_name} has {invalid_count} non-numeric values in '{col}'."
            )
        df[col] = converted
    return df


def _deduplicate_by_key(
    df: pd.DataFrame, key_columns: tuple[str, ...]
) -> tuple[pd.DataFrame, int]:
    """Drop duplicate rows based on the business primary key, keeping first."""
    before_count = len(df)
    deduped = df.drop_duplicates(subset=list(key_columns), keep="first").copy()
    removed = before_count - len(deduped)
    return deduped, removed


def _validate_no_nulls(
    df: pd.DataFrame, required_non_null_cols: tuple[str, ...], dataset_name: str
) -> None:
    """Verify critical columns contain zero missing values after cleaning."""
    null_counts = {
        col: int(df[col].isna().sum())
        for col in required_non_null_cols
        if df[col].isna().any()
    }
    if null_counts:
        raise ValueError(
            f"{dataset_name} failed post-clean null check: {null_counts}"
        )


def clean_sales_data(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningSummary]:
    """Clean, standardize, flag anomalies, and validate retail sales records.

    Args:
        df: Raw sales DataFrame loaded from CSV.

    Returns:
        Tuple of (cleaned sales DataFrame, CleaningSummary audit metrics).
    """
    cleaned = df.copy()
    input_rows = len(cleaned)

    cleaned = _strip_string_columns(cleaned)
    cleaned["Transaction Date"] = _parse_required_dates(
        cleaned["Transaction Date"], "Transaction Date", "Retail Sales"
    )
    cleaned["Is Return"] = cleaned["Is Return"].astype(int).astype(bool)
    cleaned = _coerce_numeric_columns(cleaned, SALES_NUMERIC_COLUMNS, "Retail Sales")

    # Reason of Return was 100% null in raw inspection; drop only if completely empty.
    if "Reason of Return" in cleaned.columns and cleaned["Reason of Return"].isna().all():
        cleaned = cleaned.drop(columns=["Reason of Return"])

    cleaned, duplicates_removed = _deduplicate_by_key(cleaned, SALES_PRIMARY_KEY)

    # Derived profit metric (valid because raw dataset includes COGS).
    cleaned["gross_profit"] = cleaned["Sales Amount"] - cleaned["Cogs"]

    # Anomaly flags preserve business records while making edge cases explicit.
    cleaned["is_zero_qty_sale"] = cleaned["Qty Sold"] == 0
    cleaned["has_invalid_return_sign"] = (
        (~cleaned["Is Return"] & (cleaned["Qty Sold"] < 0))
        | (cleaned["Is Return"] & (cleaned["Qty Sold"] > 0))
    )

    _validate_no_nulls(
        cleaned,
        ("Transaction Date", "Store", "Product No", "Qty Sold", "Sales Amount", "Cogs"),
        "Retail Sales",
    )

    anomalies = {
        "return_transactions": int(cleaned["Is Return"].sum()),
        "zero_qty_sales": int(cleaned["is_zero_qty_sale"].sum()),
        "invalid_return_signs": int(cleaned["has_invalid_return_sign"].sum()),
    }
    summary = CleaningSummary(
        dataset_name="Retail Sales",
        input_rows=input_rows,
        output_rows=len(cleaned),
        duplicates_removed=duplicates_removed,
        anomalies_flagged=anomalies,
    )
    return cleaned.reset_index(drop=True), summary


def clean_inventory_data(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningSummary]:
    """Clean, standardize, handle open-ended SCD dates, and validate inventory.

    Args:
        df: Raw inventory DataFrame loaded from CSV.

    Returns:
        Tuple of (cleaned inventory DataFrame, CleaningSummary audit metrics).
    """
    cleaned = df.copy()
    input_rows = len(cleaned)

    cleaned = _strip_string_columns(cleaned)
    cleaned["Start Date"] = _parse_required_dates(
        cleaned["Start Date"], "Start Date", "Retail Inventory"
    )

    # Detect open-ended SCD Type 2 sentinel ('9999-12-31') before date conversion.
    end_date_str = cleaned["End Date"].astype(str).str.strip()
    is_current_stock = end_date_str.eq(OPEN_END_DATE_SENTINEL)
    cleaned["is_current_stock"] = is_current_stock

    closed_end_dates = _parse_required_dates(
        end_date_str.where(~is_current_stock, other=pd.NA),
        "End Date",
        "Retail Inventory",
    )
    cleaned["End Date"] = closed_end_dates

    snapshot_cutoff = cleaned["Start Date"].max()
    cleaned["effective_end_date"] = closed_end_dates.fillna(snapshot_cutoff)

    cleaned = _coerce_numeric_columns(
        cleaned, INVENTORY_NUMERIC_COLUMNS, "Retail Inventory"
    )

    cleaned, duplicates_removed = _deduplicate_by_key(cleaned, INVENTORY_PRIMARY_KEY)

    cleaned["snapshot_duration_days"] = (
        cleaned["effective_end_date"] - cleaned["Start Date"]
    ).dt.days + 1

    # Flag negative/zero inventory edge cases without discarding rows.
    cleaned["has_negative_stock"] = cleaned["Qty on hand"] < 0
    cleaned["is_out_of_stock"] = cleaned["Qty on hand"] <= 0
    cleaned["has_negative_cost"] = (
        (cleaned["Cost of Stocks"] < 0) | (cleaned["Stock Unit Cost Price"] < 0)
    )
    cleaned["is_zero_selling_price"] = cleaned["Stock Unit Selling Price"] == 0

    _validate_no_nulls(
        cleaned,
        (
            "Start Date",
            "effective_end_date",
            "Store",
            "Product No",
            "Qty on hand",
            "Cost of Stocks",
        ),
        "Retail Inventory",
    )

    anomalies = {
        "current_open_stock_rows": int(cleaned["is_current_stock"].sum()),
        "negative_stock_rows": int(cleaned["has_negative_stock"].sum()),
        "out_of_stock_rows": int(cleaned["is_out_of_stock"].sum()),
        "negative_cost_rows": int(cleaned["has_negative_cost"].sum()),
        "zero_selling_price_rows": int(cleaned["is_zero_selling_price"].sum()),
    }
    summary = CleaningSummary(
        dataset_name="Retail Inventory",
        input_rows=input_rows,
        output_rows=len(cleaned),
        duplicates_removed=duplicates_removed,
        anomalies_flagged=anomalies,
    )
    return cleaned.reset_index(drop=True), summary


SHARED_METADATA_COLUMNS: tuple[str, ...] = (
    "Supplier",
    "Product Description",
    "Product Division",
    "Product Category",
    "Product Subcategory",
    "Product Segment",
    "Sales Channel",
)


def extract_current_inventory(inventory_df: pd.DataFrame) -> pd.DataFrame:
    """Extract currently active stock records (`is_current_stock == True`).

    Args:
        inventory_df: Cleaned inventory DataFrame.

    Returns:
        Active inventory DataFrame with one row per `(Store, Product No)`.

    Raises:
        ValueError: If active stock contains duplicate `(Store, Product No)` keys.
    """
    current = inventory_df.loc[inventory_df["is_current_stock"]].copy()
    dup_count = int(current.duplicated(subset=["Store", "Product No"]).sum())
    if dup_count > 0:
        raise ValueError(
            f"Current inventory has {dup_count} duplicate (Store, Product No) keys."
        )
    return current.reset_index(drop=True)


def build_store_product_summary(
    sales_df: pd.DataFrame, current_inventory_df: pd.DataFrame
) -> pd.DataFrame:
    """Merge aggregated store-product sales with active stock via outer 1:1 join.

    Uses an outer join so neither historical-only sales items nor zero-sales
    (dead-stock) active inventory items are silently dropped.

    Args:
        sales_df: Cleaned sales DataFrame.
        current_inventory_df: Active stock DataFrame from `extract_current_inventory`.

    Returns:
        Merged Store x Product summary DataFrame validated as one-to-one.
    """
    sales_agg = (
        sales_df.groupby(["Store", "Product No"], as_index=False)
        .agg(
            {
                **{col: "first" for col in SHARED_METADATA_COLUMNS},
                "Qty Sold": "sum",
                "Sales Amount": "sum",
                "Cogs": "sum",
                "gross_profit": "sum",
                "Number of Transactions": "sum",
                "Is Return": "sum",
                "Transaction Date": ["min", "max"],
            }
        )
    )
    sales_agg.columns = [
        "Store",
        "Product No",
        *SHARED_METADATA_COLUMNS,
        "total_qty_sold",
        "total_sales_amount",
        "total_cogs",
        "total_gross_profit",
        "total_transactions",
        "return_row_count",
        "first_sale_date",
        "last_sale_date",
    ]

    inv_selected = current_inventory_df[
        [
            "Store",
            "Product No",
            *SHARED_METADATA_COLUMNS,
            "Stock Status",
            "Store Type",
            "Start Date",
            "Qty on hand",
            "Stocks Selling Amount",
            "Cost of Stocks",
            "Stock Unit Selling Price",
            "Stock Unit Cost Price",
            "has_negative_stock",
            "is_out_of_stock",
            "has_negative_cost",
        ]
    ].rename(
        columns={
            "Stock Status": "stock_status",
            "Store Type": "store_type",
            "Start Date": "stock_start_date",
            "Qty on hand": "qty_on_hand",
            "Stocks Selling Amount": "stock_selling_amount",
            "Cost of Stocks": "cost_of_stocks",
            "Stock Unit Selling Price": "stock_unit_selling_price",
            "Stock Unit Cost Price": "stock_unit_cost_price",
        }
    )

    merged = pd.merge(
        sales_agg,
        inv_selected,
        on=["Store", "Product No"],
        how="outer",
        suffixes=("_sales", "_inv"),
        validate="one_to_one",
    )

    for col in SHARED_METADATA_COLUMNS:
        sales_col = f"{col}_sales"
        inv_col = f"{col}_inv"
        merged[col] = merged[sales_col].combine_first(merged[inv_col])
        merged = merged.drop(columns=[sales_col, inv_col])

    merged["has_sales_history"] = merged["total_transactions"].notna()
    merged["has_active_stock_record"] = merged["qty_on_hand"].notna()

    zero_fill_cols = (
        "total_qty_sold",
        "total_sales_amount",
        "total_cogs",
        "total_gross_profit",
        "total_transactions",
        "return_row_count",
        "qty_on_hand",
        "stock_selling_amount",
        "cost_of_stocks",
        "stock_unit_selling_price",
        "stock_unit_cost_price",
    )
    for col in zero_fill_cols:
        merged[col] = merged[col].fillna(0)

    for int_col in ("total_transactions", "return_row_count", "qty_on_hand"):
        merged[int_col] = merged[int_col].astype("int64")

    for bool_col in ("has_negative_stock", "is_out_of_stock", "has_negative_cost"):
        merged[bool_col] = merged[bool_col].fillna(False).astype(bool)

    return merged.reset_index(drop=True)


def save_processed_datasets(
    datasets: dict[str, pd.DataFrame], processed_dir: Path | None = None
) -> dict[str, Path]:
    """Save cleaned DataFrames as CSV files inside the processed data directory.

    Args:
        datasets: Mapping of output base filename (without `.csv`) to DataFrame.
        processed_dir: Target folder; defaults to `DataPaths().processed_dir`.

    Returns:
        Mapping of dataset name to the saved CSV file path.
    """
    output_dir = processed_dir if processed_dir is not None else DataPaths().processed_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    saved_paths: dict[str, Path] = {}
    for name, df in datasets.items():
        target = output_dir / f"{name}.csv"
        df.to_csv(target, index=False)
        saved_paths[name] = target
    return saved_paths


def run_phase2_pipeline(paths: DataPaths | None = None) -> dict[str, Path]:
    """Execute the full Phase 2 load, clean, merge, and save pipeline."""
    active_paths = paths if paths is not None else DataPaths()

    raw_sales = load_sales_data(active_paths.sales_path)
    raw_inventory = load_inventory_data(active_paths.inventory_path)

    sales_clean, sales_summary = clean_sales_data(raw_sales)
    inventory_clean, inv_summary = clean_inventory_data(raw_inventory)
    current_inventory = extract_current_inventory(inventory_clean)
    store_product_summary = build_store_product_summary(sales_clean, current_inventory)

    saved = save_processed_datasets(
        {
            "sales_cleaned": sales_clean,
            "inventory_cleaned": inventory_clean,
            "current_inventory": current_inventory,
            "store_product_summary": store_product_summary,
        },
        processed_dir=active_paths.processed_dir,
    )

    print(f"[Phase 2] {sales_summary}")
    print(f"[Phase 2] {inv_summary}")
    print(
        f"[Phase 2] current_inventory={len(current_inventory):,} rows | "
        f"store_product_summary={len(store_product_summary):,} rows"
    )
    for name, path in saved.items():
        print(f"  Saved {name}: {path}")
    return saved


if __name__ == "__main__":
    run_phase2_pipeline()
