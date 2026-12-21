"""Data loading and schema validation utilities for raw retail datasets."""

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd


DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parent.parent

SALES_REQUIRED_COLUMNS: tuple[str, ...] = (
    "Transaction Date",
    "Sales Type",
    "Is Return",
    "Reason of Return",
    "Supplier",
    "Product No",
    "Product Description",
    "Product Division",
    "Product Category",
    "Product Subcategory",
    "Product Segment",
    "Store",
    "Sales Channel",
    "Qty Sold",
    "Sales Amount",
    "Cogs",
    "Number of Transactions",
)

INVENTORY_REQUIRED_COLUMNS: tuple[str, ...] = (
    "Start Date",
    "End Date",
    "Stock Status",
    "Supplier",
    "Product No",
    "Product Description",
    "Product Division",
    "Product Category",
    "Product Subcategory",
    "Product Segment",
    "Store",
    "Store Type",
    "Sales Channel",
    "Qty on hand",
    "Stocks Selling Amount",
    "Cost of Stocks",
    "Stock Unit Selling Price",
    "Stock Unit Cost Price",
)


@dataclass(frozen=True)
class DataPaths:
    """Configuration container for raw and processed dataset file paths."""

    raw_dir: Path = DEFAULT_PROJECT_ROOT / "data" / "raw"
    processed_dir: Path = DEFAULT_PROJECT_ROOT / "data" / "processed"
    sales_filename: str = "retail_sales_ml_apl.csv"
    inventory_filename: str = "retail_inventory_ml_apl.csv"

    @property
    def sales_path(self) -> Path:
        """Full path to the raw sales CSV."""
        return self.raw_dir / self.sales_filename

    @property
    def inventory_path(self) -> Path:
        """Full path to the raw inventory CSV."""
        return self.raw_dir / self.inventory_filename


def validate_required_columns(
    df: pd.DataFrame, required_columns: Iterable[str], dataset_name: str
) -> None:
    """Ensure all expected columns exist in the loaded DataFrame.

    Args:
        df: Loaded DataFrame to validate.
        required_columns: Column names required for downstream processing.
        dataset_name: Label used in error messages for clarity.

    Raises:
        ValueError: If one or more required columns are missing.
    """
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(
            f"{dataset_name} is missing required columns: {missing_columns}"
        )


def load_csv_with_schema(
    file_path: Path,
    required_columns: Iterable[str],
    dataset_name: str,
) -> pd.DataFrame:
    """Load a CSV file and verify its schema against required columns.

    Args:
        file_path: Path to the CSV file.
        required_columns: Expected column names.
        dataset_name: Human-readable dataset label for diagnostics.

    Returns:
        Loaded Pandas DataFrame.

    Raises:
        FileNotFoundError: If `file_path` does not exist or is not a file.
        ValueError: If the CSV is empty, malformed, or fails schema validation.
    """
    if not file_path.is_file():
        raise FileNotFoundError(f"{dataset_name} file not found: {file_path}")

    try:
        df = pd.read_csv(file_path, low_memory=False)
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"{dataset_name} CSV file is empty: {file_path}") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(
            f"Failed to parse {dataset_name} CSV file: {file_path}"
        ) from exc

    if df.empty:
        raise ValueError(f"{dataset_name} CSV contains headers only (0 rows): {file_path}")

    validate_required_columns(df, required_columns, dataset_name)
    return df


def load_sales_data(file_path: Path | None = None) -> pd.DataFrame:
    """Load and schema-validate the raw retail sales dataset."""
    target_path = file_path if file_path is not None else DataPaths().sales_path
    return load_csv_with_schema(
        file_path=target_path,
        required_columns=SALES_REQUIRED_COLUMNS,
        dataset_name="Retail Sales",
    )


def load_inventory_data(file_path: Path | None = None) -> pd.DataFrame:
    """Load and schema-validate the raw retail inventory dataset."""
    target_path = file_path if file_path is not None else DataPaths().inventory_path
    return load_csv_with_schema(
        file_path=target_path,
        required_columns=INVENTORY_REQUIRED_COLUMNS,
        dataset_name="Retail Inventory",
    )
