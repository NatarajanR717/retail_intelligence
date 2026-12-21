"""Unit tests for `src.visualization` chart builders."""

from pathlib import Path

from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import pandas as pd

from src.visualization import (
    plot_daily_sales_trend,
    plot_division_revenue_donut,
    plot_inventory_health_and_turnover,
    plot_monthly_sales_trend,
    plot_sale_amount_histogram,
    plot_sales_type_margin_bar,
    plot_stockout_risk_bar,
    plot_store_performance_bar,
    plot_top_categories_bar,
    save_figure,
)


def test_all_chart_builders_return_figures_and_save_png(tmp_path: Path) -> None:
    """Each chart builder creates a valid Matplotlib Figure and saves cleanly."""
    plt.switch_backend("Agg")

    monthly = pd.DataFrame(
        {
            "year_month": ["2026-01", "2026-02"],
            "net_revenue": [100000.0, 80000.0],
            "gross_profit": [45000.0, 35000.0],
            "is_partial_month": [False, True],
        }
    )
    daily = pd.DataFrame(
        {
            "Transaction Date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "net_revenue": [5000.0, 7000.0],
            "rolling_7d_revenue": [5000.0, 6000.0],
        }
    )
    category = pd.DataFrame(
        {
            "Product Category": ["Cat A", "Cat B"],
            "net_revenue": [60000.0, 40000.0],
            "gross_margin_pct": [45.0, 38.0],
        }
    )
    stores = pd.DataFrame(
        {
            "Store": ["STR-1", "STR-2"],
            "net_revenue": [70000.0, 30000.0],
        }
    )
    sales_type = pd.DataFrame(
        {
            "Sales Type": ["Full Price", "Clearance"],
            "gross_margin_pct": [48.0, -25.0],
        }
    )
    sales_rows = pd.DataFrame(
        {
            "Is Return": [False, False, False, True],
            "Sales Amount": [50.0, 90.0, 120.0, -50.0],
        }
    )
    divisions = pd.DataFrame(
        {
            "Product Division": ["Scholar Footwear", "Femme Footwear"],
            "net_revenue": [70000.0, 30000.0],
        }
    )
    stock_health = pd.DataFrame(
        {
            "stock_health_bucket": ["Low Stock (1-2)", "Healthy Stock (>=3)"],
            "sku_store_count": [15, 10],
            "share_pct": [60.0, 40.0],
        }
    )
    turnover = pd.DataFrame(
        {
            "Product Division": ["Scholar Footwear", "Femme Footwear"],
            "annualized_turnover": [4.2, 2.8],
            "days_of_inventory": [87.0, 130.0],
        }
    )
    reorder = pd.DataFrame(
        {
            "Product No": ["P1", "P2"],
            "stockout_risk": ["Critical (Out of Stock)", "Healthy (>30d)"],
        }
    )

    figs = [
        plot_monthly_sales_trend(monthly),
        plot_daily_sales_trend(daily),
        plot_top_categories_bar(category, top_n=2),
        plot_store_performance_bar(stores, top_n=2),
        plot_sales_type_margin_bar(sales_type),
        plot_sale_amount_histogram(sales_rows),
        plot_division_revenue_donut(divisions),
        plot_inventory_health_and_turnover(stock_health, turnover),
        plot_stockout_risk_bar(reorder),
    ]

    for idx, fig in enumerate(figs):
        assert isinstance(fig, Figure)
        out = save_figure(fig, tmp_path / f"chart_{idx}.png")
        assert out.is_file() and out.stat().st_size > 0
