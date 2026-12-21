"""Sales trend, product ranking, category hierarchy, and store analytics."""

import numpy as np
import pandas as pd

from src.metrics import (
    calculate_gross_margin_pct,
    calculate_mom_growth_pct,
    calculate_return_rate_pct,
    safe_divide,
)


VALID_HIERARCHY_LEVELS: tuple[str, ...] = (
    "Product Division",
    "Product Category",
    "Product Subcategory",
    "Product Segment",
)

WEEKDAY_ORDER: tuple[str, ...] = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def _validate_non_empty(df: pd.DataFrame, context: str) -> None:
    """Fail fast if a required input DataFrame has zero rows."""
    if df.empty:
        raise ValueError(f"Cannot compute {context}: sales DataFrame is empty.")


def _aggregate_sales_performance(
    sales_df: pd.DataFrame, group_cols: list[str]
) -> pd.DataFrame:
    """Aggregate core sales, profit, margin, and return metrics by `group_cols`."""
    _validate_non_empty(sales_df, f"sales performance by {group_cols}")

    grouped = (
        sales_df.groupby(group_cols, as_index=False)
        .agg(
            record_count=("Product No", "count"),
            transactions=("Number of Transactions", "sum"),
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            total_cogs=("Cogs", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rows=("Is Return", "sum"),
        )
    )
    grouped["gross_margin_pct"] = np.round(
        calculate_gross_margin_pct(grouped["gross_profit"], grouped["net_revenue"]), 2
    )
    grouped["return_rate_pct"] = np.round(
        calculate_return_rate_pct(grouped["return_rows"], grouped["record_count"]), 2
    )
    grouped["avg_transaction_value"] = np.round(
        safe_divide(grouped["net_revenue"], grouped["transactions"]), 2
    )
    return grouped


def get_monthly_sales_trend(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly net revenue, profit, return rate, MoM growth, and partial flag."""
    _validate_non_empty(sales_df, "monthly sales trend")

    df = sales_df.copy()
    dates = pd.to_datetime(df["Transaction Date"])
    df["year_month"] = dates.dt.to_period("M").astype(str)
    df["days_in_month"] = dates.dt.days_in_month

    monthly = (
        df.groupby("year_month", as_index=False)
        .agg(
            active_days=("Transaction Date", "nunique"),
            days_in_month=("days_in_month", "first"),
            record_count=("Product No", "count"),
            transactions=("Number of Transactions", "sum"),
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            total_cogs=("Cogs", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rows=("Is Return", "sum"),
        )
        .sort_values("year_month")
        .reset_index(drop=True)
    )

    monthly["is_partial_month"] = monthly["active_days"] < monthly["days_in_month"]
    monthly["gross_margin_pct"] = np.round(
        calculate_gross_margin_pct(monthly["gross_profit"], monthly["net_revenue"]), 2
    )
    monthly["return_rate_pct"] = np.round(
        calculate_return_rate_pct(monthly["return_rows"], monthly["record_count"]), 2
    )
    monthly["mom_revenue_growth_pct"] = np.round(
        calculate_mom_growth_pct(monthly["net_revenue"]), 2
    )
    return monthly


def get_daily_sales_trend(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Compute daily sales time series with a 7-day rolling revenue average."""
    _validate_non_empty(sales_df, "daily sales trend")

    daily = (
        sales_df.groupby("Transaction Date", as_index=False)
        .agg(
            transactions=("Number of Transactions", "sum"),
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rows=("Is Return", "sum"),
        )
        .sort_values("Transaction Date")
        .reset_index(drop=True)
    )
    daily["day_of_week"] = pd.to_datetime(daily["Transaction Date"]).dt.day_name()
    daily["gross_margin_pct"] = np.round(
        calculate_gross_margin_pct(daily["gross_profit"], daily["net_revenue"]), 2
    )
    daily["rolling_7d_revenue"] = (
        daily["net_revenue"].rolling(window=7, min_periods=1).mean().round(2)
    )
    return daily


def get_weekday_performance(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Compute average daily revenue and transactions by day of week (Mon-Sun)."""
    daily = get_daily_sales_trend(sales_df)
    weekday = (
        daily.groupby("day_of_week", as_index=False)
        .agg(
            days_observed=("Transaction Date", "count"),
            avg_daily_revenue=("net_revenue", "mean"),
            avg_daily_profit=("gross_profit", "mean"),
            avg_daily_transactions=("transactions", "mean"),
        )
        .set_index("day_of_week")
        .reindex(list(WEEKDAY_ORDER))
        .reset_index()
    )
    for col in ("avg_daily_revenue", "avg_daily_profit", "avg_daily_transactions"):
        weekday[col] = weekday[col].round(2)
    return weekday


def get_category_performance(
    sales_df: pd.DataFrame, level: str = "Product Category"
) -> pd.DataFrame:
    """Analyze sales and margin performance across any valid product hierarchy level."""
    if level not in VALID_HIERARCHY_LEVELS:
        raise ValueError(
            f"Invalid hierarchy level '{level}'. Must be one of {VALID_HIERARCHY_LEVELS}."
        )

    perf = _aggregate_sales_performance(sales_df, [level]).sort_values(
        "net_revenue", ascending=False
    )
    total_rev = float(perf["net_revenue"].sum())
    perf["revenue_share_pct"] = np.round(
        safe_divide(perf["net_revenue"], total_rev) * 100.0, 2
    )
    return perf.reset_index(drop=True)


def get_store_performance(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Rank all stores by net revenue with margin, ATV, and return metrics."""
    perf = _aggregate_sales_performance(sales_df, ["Store"]).sort_values(
        "net_revenue", ascending=False
    )
    perf = perf.reset_index(drop=True)
    perf["revenue_rank"] = perf.index + 1
    return perf


def get_sales_type_performance(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Compare Full Price, Promo, Markdown, and Clearance performance."""
    perf = _aggregate_sales_performance(sales_df, ["Sales Type"]).sort_values(
        "net_revenue", ascending=False
    )
    total_rev = float(perf["net_revenue"].sum())
    perf["revenue_share_pct"] = np.round(
        safe_divide(perf["net_revenue"], total_rev) * 100.0, 2
    )
    return perf.reset_index(drop=True)


def get_product_ranking(
    sales_df: pd.DataFrame,
    top_n: int | None = None,
    ascending: bool = False,
) -> pd.DataFrame:
    """Rank SKUs by net revenue with ABC Pareto tiers (`A` <=80%, `B` <=95%, `C` >95%).

    Args:
        sales_df: Cleaned sales DataFrame.
        top_n: Optional row limit after sorting.
        ascending: If True, return lowest-revenue SKUs first (worst sellers).

    Returns:
        Ranked SKU performance DataFrame.
    """
    perf = _aggregate_sales_performance(
        sales_df,
        ["Product No", "Product Description", "Product Division", "Product Category"],
    ).sort_values("net_revenue", ascending=False)
    perf = perf.reset_index(drop=True)
    perf["revenue_rank"] = perf.index + 1

    positive_rev_sum = float(perf.loc[perf["net_revenue"] > 0, "net_revenue"].sum())
    cum_rev_pct = safe_divide(
        perf["net_revenue"].clip(lower=0).cumsum(), positive_rev_sum
    ) * 100.0
    perf["cum_revenue_pct"] = np.round(cum_rev_pct, 2)
    perf["abc_tier"] = np.select(
        [
            perf["net_revenue"] <= 0,
            cum_rev_pct <= 80.0,
            cum_rev_pct <= 95.0,
        ],
        ["C", "A", "B"],
        default="C",
    )

    if ascending:
        perf = perf.sort_values("net_revenue", ascending=True).reset_index(drop=True)

    return perf.head(top_n).copy() if top_n is not None else perf
