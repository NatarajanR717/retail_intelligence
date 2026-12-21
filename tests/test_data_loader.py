"""Unit tests for `src.data_loader`."""

from pathlib import Path

import pandas as pd
import pytest

from src.data_loader import (
    INVENTORY_REQUIRED_COLUMNS,
    SALES_REQUIRED_COLUMNS,
    load_inventory_data,
    load_sales_data,
    validate_required_columns,
)


def _write_sample_csv(path: Path, columns: tuple[str, ...], rows: list[dict]) -> Path:
    df = pd.DataFrame(rows, columns=list(columns))
    df.to_csv(path, index=False)
    return path


def test_load_sales_data_valid(tmp_path: Path) -> None:
    """Valid sales CSV loads cleanly with exact required columns."""
    row = {col: "x" for col in SALES_REQUIRED_COLUMNS}
    row.update({"Is Return": 0, "Qty Sold": 1, "Sales Amount": 50.0, "Cogs": 25.0, "Number of Transactions": 1})
    csv_path = _write_sample_csv(tmp_path / "sales.csv", SALES_REQUIRED_COLUMNS, [row])

    loaded = load_sales_data(csv_path)
    assert loaded.shape == (1, len(SALES_REQUIRED_COLUMNS))


def test_load_inventory_data_valid(tmp_path: Path) -> None:
    """Valid inventory CSV loads cleanly with exact required columns."""
    row = {col: "x" for col in INVENTORY_REQUIRED_COLUMNS}
    row.update(
        {
            "Qty on hand": 3,
            "Stocks Selling Amount": 150.0,
            "Cost of Stocks": 75.0,
            "Stock Unit Selling Price": 50.0,
            "Stock Unit Cost Price": 25.0,
        }
    )
    csv_path = _write_sample_csv(tmp_path / "inv.csv", INVENTORY_REQUIRED_COLUMNS, [row])

    loaded = load_inventory_data(csv_path)
    assert loaded.shape == (1, len(INVENTORY_REQUIRED_COLUMNS))


def test_load_missing_file_raises(tmp_path: Path) -> None:
    """Missing file path raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        load_sales_data(tmp_path / "does_not_exist.csv")


def test_load_empty_file_raises(tmp_path: Path) -> None:
    """Zero-byte CSV file raises ValueError."""
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="empty"):
        load_sales_data(empty_file)


def test_load_header_only_csv_raises(tmp_path: Path) -> None:
    """CSV with headers only (0 data rows) raises ValueError."""
    header_only = _write_sample_csv(tmp_path / "headers.csv", SALES_REQUIRED_COLUMNS, [])

    with pytest.raises(ValueError, match="0 rows"):
        load_sales_data(header_only)


def test_validate_required_columns_missing_raises() -> None:
    """Missing expected columns raises ValueError listing missing names."""
    df = pd.DataFrame({"Store": ["STR-1001"]})
    with pytest.raises(ValueError, match="Product No"):
        validate_required_columns(df, ["Store", "Product No"], "Test Dataset")
