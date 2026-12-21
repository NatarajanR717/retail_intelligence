"""Phase 1: Raw Dataset Inspection Script.

Loads the raw retail sales and inventory CSV files from `data/raw/` without
modifying them and prints schema, missing values, duplicates, unique counts,
numeric summaries, and date ranges.
"""

from pathlib import Path
import sys
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
print(f"Project root directory: {PROJECT_ROOT}")
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
SALES_FILE = RAW_DATA_DIR / "retail_sales_ml_apl.csv"
INVENTORY_FILE = RAW_DATA_DIR / "retail_inventory_ml_apl.csv"


def load_csv(file_path: Path) -> pd.DataFrame:
    """Load a CSV file safely from disk into a Pandas DataFrame.

    Args:
        file_path: Path to the target CSV file.

    Returns:
        Loaded DataFrame.

    Raises:
        FileNotFoundError: If the file does not exist at `file_path`.
        ValueError: If the CSV file is empty or cannot be parsed.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Raw data file not found: {file_path}")

    try:
        return pd.read_csv(file_path, low_memory=False)
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"CSV file is empty: {file_path}") from exc


def inspect_dataframe(df: pd.DataFrame, dataset_name: str) -> None:
    """Print structural, missing-value, duplicate, and numeric summaries.

    Args:
        df: DataFrame to inspect.
        dataset_name: Human-readable label for section headers.
    """
    separator = "=" * 70
    print(f"\n{separator}")
    print(f"DATASET: {dataset_name}")
    print(separator)

    rows, cols = df.shape
    print(f"Shape: {rows:,} rows x {cols} columns")

    duplicate_count = int(df.duplicated().sum())
    print(f"Exact duplicate rows: {duplicate_count:,}")

    summary_table = pd.DataFrame(
        {
            "dtype": df.dtypes.astype(str),
            "missing_count": df.isna().sum(),
            "missing_pct": (df.isna().mean() * 100).round(2),
            "unique_count": df.nunique(dropna=True),
        }
    )
    print("\n--- Column Summary ---")
    print(summary_table.to_string())

    numeric_summary = df.select_dtypes(include="number").describe().T
    print("\n--- Numeric Columns Summary ---")
    print(numeric_summary.to_string())


def inspect_date_columns(
    df: pd.DataFrame, date_columns: list[str], dataset_name: str
) -> None:
    """Parse date columns safely on copies and print min, max, and invalid counts.

    Args:
        df: Source DataFrame.
        date_columns: Column names expected to contain dates.
        dataset_name: Human-readable label for section headers.
    """
    print(f"\n--- Date Range Check ({dataset_name}) ---")
    for col in date_columns:
        if col not in df.columns:
            print(f"  [MISSING COLUMN] {col}")
            continue

        parsed = pd.to_datetime(df[col], errors="coerce")
        invalid_count = int(parsed.isna().sum() - df[col].isna().sum())
        print(
            f"  {col}: min={parsed.min().date()} | max={parsed.max().date()} "
            f"| invalid_dates={invalid_count:,}"
        )


def main() -> int:
    """Run Phase 1 inspection on both raw retail CSV datasets."""
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 140)

    try:
        sales_df = load_csv(SALES_FILE)
        inventory_df = load_csv(INVENTORY_FILE)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error loading dataset: {exc}", file=sys.stderr)
        return 1

    inspect_dataframe(sales_df, "Retail Sales (retail_sales_ml_apl.csv)")
    inspect_date_columns(sales_df, ["Transaction Date"], "Retail Sales")

    inspect_dataframe(inventory_df, "Retail Inventory (retail_inventory_ml_apl.csv)")
    inspect_date_columns(
        inventory_df, ["Start Date", "End Date"], "Retail Inventory"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
