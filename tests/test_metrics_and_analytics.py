"""Unit tests for `src.metrics`, `src.sales_analysis`, and `src.inventory_analysis`."""

import math

import numpy as np
import pandas as pd
import pytest

from src.inventory_analysis import (
    classify_product_movement,
    get_dead_stock_items,
    get_inventory_turnover_by_group,
    get_reorder_recommendations,
    get_stock_health_summary,
)
from src.metrics import (
    calculate_days_of_inventory,
    calculate_gross_margin_pct,
    calculate_inventory_turnover,
    calculate_mom_growth_pct,
    compute_executive_kpis,
    safe_divide,
)
from src.sales_analysis import (
    get_category_performance,
    get_daily_sales_trend,
    get_monthly_sales_trend,
    get_product_ranking,
    get_store_performance,
    get_weekday_performance,
)


def _sample_sales_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Transaction Date": pd.to_datetime(
                ["2026-01-05", "2026-01-06", "2026-02-02", "2026-02-02"]
            ),
            "Sales Type": ["Full Price", "Promo", "Full Price", "Full Price"],
            "Is Return": [False, False, False, True],
            "Product No": ["P1", "P2", "P1", "P2"],
            "Product Description": ["Desc 1", "Desc 2", "Desc 1", "Desc 2"],
            "Product Division": ["Div A", "Div B", "Div A", "Div B"],
            "Product Category": ["Cat 1", "Cat 2", "Cat 1", "Cat 2"],
            "Product Subcategory": ["Sub 1", "Sub 2", "Sub 1", "Sub 2"],
            "Product Segment": ["Seg 1", "Seg 2", "Seg 1", "Seg 2"],
            "Store": ["STR-1", "STR-2", "STR-1", "STR-2"],
            "Qty Sold": [5.0, 2.0, 4.0, -1.0],
            "Sales Amount": [500.0, 100.0, 400.0, -50.0],
            "Cogs": [250.0, 60.0, 200.0, -30.0],
            "gross_profit": [250.0, 40.0, 200.0, -20.0],
            "Number of Transactions": [2, 1, 2, 1],
        }
    )


def _sample_current_inventory_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Store": ["STR-1", "STR-2", "STR-2"],
            "Product No": ["P1", "P2", "P3"],
            "Product Division": ["Div A", "Div B", "Div B"],
            "Qty on hand": [1, 0, -1],
            "Cost of Stocks": [50.0, 0.0, -20.0],
            "Stocks Selling Amount": [100.0, 0.0, -40.0],
        }
    )


def test_metrics_edge_cases() -> None:
    """Zero divisors, MoM zero base, and zero turnover behave safely."""
    assert safe_divide(10.0, 0.0, default=-1.0) == -1.0
    arr = safe_divide(np.array([10.0, 20.0]), np.array([2.0, 0.0]), default=0.0)
    assert arr.tolist() == [5.0, 0.0]

    assert calculate_gross_margin_pct(50.0, 200.0) == pytest.approx(25.0)
    assert calculate_inventory_turnover(300.0, 100.0) == pytest.approx(3.0)
    assert math.isnan(calculate_days_of_inventory(0.0))

    mom = calculate_mom_growth_pct(pd.Series([0.0, 100.0, 150.0]))
    assert pd.isna(mom.iloc[0])
    assert pd.isna(mom.iloc[1])
    assert mom.iloc[2] == pytest.approx(50.0)

    with pytest.raises(ValueError, match="empty"):
        compute_executive_kpis(pd.DataFrame(), _sample_current_inventory_df())


def test_compute_executive_kpis_and_sales_analysis() -> None:
    """Executive KPIs, monthly partial flags, rankings, and ABC tiers match expectations."""
    sales = _sample_sales_df()
    inv = _sample_current_inventory_df()

    kpis = compute_executive_kpis(sales, inv)
    assert kpis.net_revenue == pytest.approx(950.0)
    assert kpis.gross_profit == pytest.approx(470.0)
    assert kpis.total_transactions == 6

    monthly = get_monthly_sales_trend(sales)
    assert len(monthly) == 2
    assert bool(monthly["is_partial_month"].all())

    daily = get_daily_sales_trend(sales)
    assert len(daily) == 3
    assert "rolling_7d_revenue" in daily.columns

    weekday = get_weekday_performance(sales)
    assert len(weekday) == 7

    stores = get_store_performance(sales)
    assert stores.iloc[0]["Store"] == "STR-1"
    assert stores.iloc[0]["revenue_rank"] == 1

    worst_first = get_product_ranking(sales, top_n=1, ascending=True)
    assert worst_first.iloc[0]["Product No"] == "P2"
    assert worst_first.iloc[0]["abc_tier"] in {"B", "C"}

    with pytest.raises(ValueError, match="Invalid hierarchy level"):
        get_category_performance(sales, level="Bad Column")


def test_inventory_analysis_reorder_cogs_fallback_and_dead_stock() -> None:
    """Reorder ignores inactive rows, uses COGS fallback when unit cost is 0, and finds dead stock."""
    sales = _sample_sales_df()
    inv = _sample_current_inventory_df()

    health = get_stock_health_summary(inv)
    assert health["sku_store_count"].sum() == 3

    turnover = get_inventory_turnover_by_group(sales, inv, "Product Division")
    assert set(turnover["Product Division"]) == {"Div A", "Div B"}
    with pytest.raises(ValueError):
        get_inventory_turnover_by_group(sales, inv, "NonExistentCol")

    summary = pd.DataFrame(
        {
            "Store": ["STR-1", "STR-2", "STR-3"],
            "Product No": ["P1", "P2", "P-OLD"],
            "Product Description": ["Item 1", "Item 2", "Old Item"],
            "Product Division": ["Div A", "Div B", "Div A"],
            "Product Category": ["Cat 1", "Cat 2", "Cat 1"],
            "first_sale_date": pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-01"]),
            "last_sale_date": pd.to_datetime(["2026-01-30", "2026-01-30", "2026-01-30"]),
            "total_qty_sold": [30.0, 0.0, 60.0],
            "total_sales_amount": [3000.0, 0.0, 6000.0],
            "total_cogs": [1500.0, 0.0, 3000.0],
            "total_gross_profit": [1500.0, 0.0, 3000.0],
            "qty_on_hand": [0, 8, 0],
            "cost_of_stocks": [0.0, 400.0, 0.0],
            "stock_unit_cost_price": [0.0, 50.0, 0.0],
            "has_sales_history": [True, False, True],
            "has_active_stock_record": [True, True, False],
        }
    )

    movement = classify_product_movement(summary, period_days=30)
    assert set(movement["movement_class"]) & {"Fast Mover", "Dead Stock (No Sales)"}

    reorders = get_reorder_recommendations(
        summary, period_days=30, reorder_threshold_days=14, target_cover_days=30
    )
    # P-OLD is excluded because has_active_stock_record is False
    assert "P-OLD" not in reorders["Product No"].values
    p1_row = reorders[reorders["Product No"] == "P1"].iloc[0]
    assert p1_row["recommended_reorder_qty"] == 30
    # Unit COGS fallback: 1500 / 30 = $50/unit -> 30 * 50 = $1500
    assert p1_row["estimated_reorder_cost"] == pytest.approx(1500.0)

    dead = get_dead_stock_items(summary)
    assert len(dead) == 1
    assert dead.iloc[0]["Product No"] == "P2"
