"""Inventory health, turnover, movement classification, stock-out risk, and reorder logic."""

import numpy as np
import pandas as pd

from src.metrics import (
    calculate_days_of_inventory,
    calculate_inventory_turnover,
    safe_divide,
)


def _validate_non_empty(df: pd.DataFrame, context: str) -> None:
    """Fail fast if a required DataFrame has zero rows."""
    if df.empty:
        raise ValueError(f"Cannot compute {context}: DataFrame is empty.")


def get_stock_health_summary(current_inventory_df: pd.DataFrame) -> pd.DataFrame:
    """Bucket active Store x SKU inventory records by stock quantity level."""
    _validate_non_empty(current_inventory_df, "stock health summary")

    df = current_inventory_df.copy()
    qty = df["Qty on hand"]
    df["stock_health_bucket"] = np.select(
        [qty < 0, qty == 0, qty.between(1, 2)],
        ["Negative Stock (<0)", "Out of Stock (0)", "Low Stock (1-2)"],
        default="Healthy Stock (>=3)",
    )

    summary = (
        df.groupby("stock_health_bucket", as_index=False)
        .agg(
            sku_store_count=("Product No", "count"),
            total_units=("Qty on hand", "sum"),
            total_cost_value=("Cost of Stocks", "sum"),
            total_selling_value=("Stocks Selling Amount", "sum"),
        )
        .sort_values("sku_store_count", ascending=False)
        .reset_index(drop=True)
    )
    total_rows = len(df)
    summary["share_pct"] = np.round((summary["sku_store_count"] / total_rows) * 100.0, 2)
    return summary


def get_inventory_turnover_by_group(
    sales_df: pd.DataFrame,
    current_inventory_df: pd.DataFrame,
    group_col: str = "Product Division",
) -> pd.DataFrame:
    """Compute annualized inventory turnover and days of inventory by `group_col`."""
    _validate_non_empty(sales_df, "inventory turnover (sales)")
    _validate_non_empty(current_inventory_df, "inventory turnover (inventory)")

    if group_col not in sales_df.columns or group_col not in current_inventory_df.columns:
        raise ValueError(f"'{group_col}' must exist in both sales and inventory DataFrames.")

    dates = pd.to_datetime(sales_df["Transaction Date"])
    period_days = max(int((dates.max() - dates.min()).days) + 1, 1)

    sales_agg = sales_df.groupby(group_col, as_index=False).agg(
        total_cogs=("Cogs", "sum"),
        net_revenue=("Sales Amount", "sum"),
        net_units_sold=("Qty Sold", "sum"),
    )
    inv_agg = current_inventory_df.groupby(group_col, as_index=False).agg(
        active_sku_store_pairs=("Product No", "count"),
        active_stock_units=("Qty on hand", "sum"),
        active_stock_cost=("Cost of Stocks", "sum"),
    )

    merged = pd.merge(sales_agg, inv_agg, on=group_col, how="outer").fillna(0)
    annualized_cogs = merged["total_cogs"] * (365.0 / period_days)

    turnover = calculate_inventory_turnover(annualized_cogs, merged["active_stock_cost"])
    merged["annualized_turnover"] = np.round(turnover, 2)
    merged["days_of_inventory"] = np.round(
        calculate_days_of_inventory(turnover, period_days=365), 1
    )
    return merged.sort_values("annualized_turnover", ascending=False).reset_index(drop=True)


def _infer_period_days(summary_df: pd.DataFrame) -> int:
    """Infer total observation days from `first_sale_date` and `last_sale_date`."""
    first_dates = pd.to_datetime(summary_df["first_sale_date"], errors="coerce")
    last_dates = pd.to_datetime(summary_df["last_sale_date"], errors="coerce")
    min_d = first_dates.min()
    max_d = last_dates.max()
    if pd.isna(min_d) or pd.isna(max_d):
        return 365
    return max(int((max_d - min_d).days) + 1, 1)


def classify_product_movement(
    summary_df: pd.DataFrame, period_days: int | None = None
) -> pd.DataFrame:
    """Classify SKU movement speed across the chain (Fast, Moderate, Slow, Dead).

    Aggregates `store_product_summary` to the SKU (`Product No`) level so total
    chain demand can be compared against chain-wide active stock on hand.
    """
    _validate_non_empty(summary_df, "product movement classification")

    obs_days = period_days if period_days is not None else _infer_period_days(summary_df)

    sku_df = (
        summary_df.groupby(
            ["Product No", "Product Description", "Product Division", "Product Category"],
            as_index=False,
        )
        .agg(
            total_qty_sold=("total_qty_sold", "sum"),
            total_sales_amount=("total_sales_amount", "sum"),
            total_cogs=("total_cogs", "sum"),
            total_gross_profit=("total_gross_profit", "sum"),
            active_qty_on_hand=("qty_on_hand", "sum"),
            active_stock_cost=("cost_of_stocks", "sum"),
            active_store_count=("has_active_stock_record", "sum"),
        )
    )

    positive_qty = sku_df["total_qty_sold"].clip(lower=0)
    sku_df["avg_daily_units_sold"] = np.round(positive_qty / obs_days, 4)

    active_sellers = sku_df.loc[sku_df["avg_daily_units_sold"] > 0, "avg_daily_units_sold"]
    if active_sellers.empty:
        q25, q75 = 0.0, 0.0
    else:
        q25, q75 = np.percentile(active_sellers.to_numpy(), [25, 75])

    vel = sku_df["avg_daily_units_sold"]
    sku_df["movement_class"] = np.select(
        [vel <= 0, vel >= q75, vel >= q25],
        ["Dead Stock (No Sales)", "Fast Mover", "Moderate Mover"],
        default="Slow Mover",
    )

    days_supply = np.where(
        vel > 0,
        safe_divide(sku_df["active_qty_on_hand"].clip(lower=0), vel),
        np.nan,
    )
    sku_df["days_of_supply"] = np.round(days_supply, 1)
    return sku_df.sort_values("total_sales_amount", ascending=False).reset_index(drop=True)


def get_reorder_recommendations(
    summary_df: pd.DataFrame,
    period_days: int | None = None,
    reorder_threshold_days: int = 14,
    target_cover_days: int = 30,
) -> pd.DataFrame:
    """Assess Store x SKU stock-out risk and compute reorder quantities.

    Evaluates only active assortment (`has_active_stock_record == True`) so closed
    or discontinued historical records are not falsely flagged for replenishment.
    """
    _validate_non_empty(summary_df, "reorder recommendations")
    if reorder_threshold_days <= 0 or target_cover_days <= 0:
        raise ValueError("`reorder_threshold_days` and `target_cover_days` must be positive.")

    obs_days = period_days if period_days is not None else _infer_period_days(summary_df)
    active = summary_df.loc[summary_df["has_active_stock_record"]].copy()
    if active.empty:
        raise ValueError("No active stock records (`has_active_stock_record == True`) found.")

    positive_sold = active["total_qty_sold"].clip(lower=0)
    active["avg_daily_units_sold"] = np.round(positive_sold / obs_days, 4)

    vel = active["avg_daily_units_sold"]
    qty = active["qty_on_hand"]
    days_supply = np.where(vel > 0, safe_divide(qty.clip(lower=0), vel), np.nan)
    active["days_of_supply"] = np.round(days_supply, 1)

    active["stockout_risk"] = np.select(
        [
            vel <= 0,
            qty < 0,
            qty == 0,
            active["days_of_supply"] <= reorder_threshold_days,
            active["days_of_supply"] <= 30,
        ],
        [
            "No Demand (Dead Stock)",
            "Critical (Negative Stock)",
            "Critical (Out of Stock)",
            f"High Risk (<={reorder_threshold_days}d)",
            "Medium Risk (15-30d)",
        ],
        default="Healthy (>30d)",
    )

    needs_reorder = (vel > 0) & (
        (qty <= 0) | (active["days_of_supply"] <= reorder_threshold_days)
    )
    target_units = np.ceil(vel * target_cover_days)
    raw_order_qty = np.maximum(0, target_units - qty.clip(lower=0))
    active["recommended_reorder_qty"] = np.where(needs_reorder, raw_order_qty, 0).astype(
        "int64"
    )

    # Out-of-stock rows often store 0.0 for stock_unit_cost_price; fall back to unit COGS.
    historical_unit_cogs = pd.Series(
        safe_divide(active["total_cogs"], active["total_qty_sold"], default=0.0),
        index=active.index,
    ).clip(lower=0)
    unit_cost = active["stock_unit_cost_price"].where(
        active["stock_unit_cost_price"] > 0, historical_unit_cogs
    ).clip(lower=0)
    active["estimated_reorder_cost"] = np.round(
        active["recommended_reorder_qty"] * unit_cost, 2
    )

    return active.sort_values(
        ["recommended_reorder_qty", "avg_daily_units_sold"], ascending=[False, False]
    ).reset_index(drop=True)


def get_dead_stock_items(
    summary_df: pd.DataFrame, top_n: int | None = None
) -> pd.DataFrame:
    """Return active stock items with zero sales history, ranked by tied-up cost."""
    _validate_non_empty(summary_df, "dead stock items")

    dead = summary_df.loc[
        ~summary_df["has_sales_history"]
        & summary_df["has_active_stock_record"]
        & (summary_df["qty_on_hand"] > 0)
    ].sort_values("cost_of_stocks", ascending=False)
    dead = dead.reset_index(drop=True)
    return dead.head(top_n).copy() if top_n is not None else dead
