"""Unit tests for `src.data_cleaner`."""

import pandas as pd
import pytest

from src.data_cleaner import (
    build_store_product_summary,
    clean_inventory_data,
    clean_sales_data,
    extract_current_inventory,
)
from src.data_loader import INVENTORY_REQUIRED_COLUMNS, SALES_REQUIRED_COLUMNS


def _make_sales_row(**overrides) -> dict:
    base = {col: "VAL" for col in SALES_REQUIRED_COLUMNS}
    base.update(
        {
            "Transaction Date": "2026-01-10",
            "Sales Type": "Full Price",
            "Is Return": 0,
            "Reason of Return": float("nan"),
            "Product No": "PROD-1",
            "Store": "STR-1",
            "Qty Sold": 2.0,
            "Sales Amount": 100.0,
            "Cogs": 55.0,
            "Number of Transactions": 1,
        }
    )
    base.update(overrides)
    return base


def _make_inventory_row(**overrides) -> dict:
    base = {col: "VAL" for col in INVENTORY_REQUIRED_COLUMNS}
    base.update(
        {
            "Start Date": "2026-01-01",
            "End Date": "9999-12-31",
            "Stock Status": "Full Price",
            "Product No": "PROD-1",
            "Store": "STR-1",
            "Qty on hand": 5,
            "Stocks Selling Amount": 250.0,
            "Cost of Stocks": 125.0,
            "Stock Unit Selling Price": 50.0,
            "Stock Unit Cost Price": 25.0,
        }
    )
    base.update(overrides)
    return base


def test_clean_sales_preserves_returns_and_flags_anomalies() -> None:
    """Valid returns stay intact; zero-qty and invalid return signs get flagged."""
    df = pd.DataFrame(
        [
            _make_sales_row(Store=" STR-1 "),  # normal sale with whitespace
            _make_sales_row(
                **{"Sales Type": "Full Price", "Is Return": 1, "Qty Sold": -1.0, "Sales Amount": -50.0, "Cogs": -25.0},
            ),
            _make_sales_row(
                **{"Product No": "PROD-2", "Qty Sold": 0.0, "Sales Amount": 0.0, "Cogs": 0.0}
            ),
            _make_sales_row(
                **{"Product No": "PROD-3", "Is Return": 0, "Qty Sold": -2.0, "Sales Amount": -40.0}
            ),
        ]
    )

    cleaned, summary = clean_sales_data(df)
    assert summary.output_rows == 4
    assert "Reason of Return" not in cleaned.columns
    assert cleaned.loc[0, "Store"] == "STR-1"
    assert cleaned.loc[0, "gross_profit"] == pytest.approx(45.0)
    assert summary.anomalies_flagged["return_transactions"] == 1
    assert summary.anomalies_flagged["zero_qty_sales"] == 1
    assert summary.anomalies_flagged["invalid_return_signs"] == 1


def test_clean_sales_deduplicates_primary_key_and_rejects_bad_date() -> None:
    """Duplicate primary key rows are dropped; invalid dates raise ValueError."""
    dup_df = pd.DataFrame([_make_sales_row(), _make_sales_row()])
    cleaned, summary = clean_sales_data(dup_df)
    assert summary.duplicates_removed == 1
    assert len(cleaned) == 1

    bad_date_df = pd.DataFrame([_make_sales_row(**{"Transaction Date": "not-a-date"})])
    with pytest.raises(ValueError, match="invalid dates"):
        clean_sales_data(bad_date_df)


def test_clean_inventory_handles_open_end_date_and_anomalies() -> None:
    """9999-12-31 maps to is_current_stock=True with bounded snapshot duration."""
    df = pd.DataFrame(
        [
            _make_inventory_row(**{"Start Date": "2026-01-01", "End Date": "2026-01-10"}),
            _make_inventory_row(
                **{
                    "Start Date": "2026-01-11",
                    "End Date": "9999-12-31",
                    "Product No": "PROD-2",
                    "Qty on hand": -2,
                    "Cost of Stocks": -40.0,
                    "Stock Unit Selling Price": 0.0,
                }
            ),
        ]
    )
    cleaned, summary = clean_inventory_data(df)
    assert summary.anomalies_flagged["current_open_stock_rows"] == 1
    assert summary.anomalies_flagged["negative_stock_rows"] == 1
    assert summary.anomalies_flagged["negative_cost_rows"] == 1
    assert summary.anomalies_flagged["zero_selling_price_rows"] == 1

    open_row = cleaned[cleaned["is_current_stock"]].iloc[0]
    assert pd.isna(open_row["End Date"])
    assert open_row["effective_end_date"] == pd.Timestamp("2026-01-11")
    assert open_row["snapshot_duration_days"] == 1


def test_outer_merge_conserves_revenue_and_dead_stock() -> None:
    """Outer 1:1 merge keeps both dead-stock items and sales-only items."""
    sales_raw = pd.DataFrame(
        [
            _make_sales_row(Store="STR-1", **{"Product No": "PROD-BOTH", "Sales Amount": 120.0, "Cogs": 60.0}),
            _make_sales_row(Store="STR-1", **{"Product No": "PROD-SALES-ONLY", "Sales Amount": 80.0, "Cogs": 40.0}),
        ]
    )
    inv_raw = pd.DataFrame(
        [
            _make_inventory_row(Store="STR-1", **{"Product No": "PROD-BOTH", "Qty on hand": 4}),
            _make_inventory_row(Store="STR-1", **{"Product No": "PROD-DEAD", "Qty on hand": 7}),
        ]
    )

    sales_clean, _ = clean_sales_data(sales_raw)
    inv_clean, _ = clean_inventory_data(inv_raw)
    current_inv = extract_current_inventory(inv_clean)
    merged = build_store_product_summary(sales_clean, current_inv)

    assert len(merged) == 3
    assert merged["total_sales_amount"].sum() == pytest.approx(200.0)
    assert merged["qty_on_hand"].sum() == 11

    dead_row = merged[merged["Product No"] == "PROD-DEAD"].iloc[0]
    assert bool(dead_row["has_sales_history"]) is False
    assert bool(dead_row["has_active_stock_record"]) is True
