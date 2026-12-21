"""Reusable retail KPI formulas and executive scorecard calculations."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class ExecutiveKPIs:
    """Top-level sales, margin, and inventory KPIs for reporting and dashboards."""

    period_days: int
    net_revenue: float
    gross_sales_revenue: float
    return_value: float
    total_cogs: float
    gross_profit: float
    gross_margin_pct: float
    total_transactions: int
    net_units_sold: float
    avg_transaction_value: float
    return_rate_pct: float
    active_stock_units: int
    active_stock_cost: float
    active_stock_retail_value: float
    annualized_inventory_turnover: float


def safe_divide(
    numerator: float | np.ndarray | pd.Series,
    denominator: float | np.ndarray | pd.Series,
    default: float = 0.0,
) -> float | np.ndarray:
    """Divide safely for scalars or arrays, returning `default` on zero divisor."""
    if np.ndim(numerator) == 0 and np.ndim(denominator) == 0:
        den_val = float(denominator)
        return float(numerator) / den_val if den_val != 0.0 else default

    num_arr = np.asarray(numerator, dtype=float)
    den_arr = np.asarray(denominator, dtype=float)
    return np.where(den_arr != 0.0, np.divide(num_arr, den_arr, out=np.full_like(num_arr, default, dtype=float), where=den_arr != 0.0), default)


def calculate_gross_margin_pct(
    gross_profit: float | np.ndarray | pd.Series,
    revenue: float | np.ndarray | pd.Series,
) -> float | np.ndarray:
    """Compute Gross Margin % = (Gross Profit / Net Revenue) * 100."""
    return safe_divide(gross_profit, revenue, default=0.0) * 100.0


def calculate_return_rate_pct(
    return_count: int | float | np.ndarray | pd.Series,
    total_records: int | float | np.ndarray | pd.Series,
) -> float | np.ndarray:
    """Compute Return Rate % = (Return Records / Total Records) * 100."""
    return safe_divide(return_count, total_records, default=0.0) * 100.0


def calculate_average_transaction_value(
    net_revenue: float, total_transactions: int | float
) -> float:
    """Compute Average Transaction Value (ATV) = Net Revenue / Total Transactions."""
    return float(safe_divide(net_revenue, total_transactions, default=0.0))


def calculate_mom_growth_pct(series: pd.Series) -> pd.Series:
    """Compute Month-over-Month % growth, converting zero-base infs to NaN."""
    prev = series.shift(1)
    growth = ((series - prev) / prev.where(prev != 0)) * 100.0
    return growth.replace([np.inf, -np.inf], np.nan)


def calculate_inventory_turnover(
    cogs: float | np.ndarray | pd.Series,
    inventory_cost: float | np.ndarray | pd.Series,
) -> float | np.ndarray:
    """Compute Inventory Turnover = COGS / Inventory Cost (cost-to-cost basis)."""
    return safe_divide(cogs, inventory_cost, default=0.0)


def calculate_days_of_inventory(
    turnover: float | np.ndarray | pd.Series, period_days: int = 365
) -> float | np.ndarray:
    """Compute Days of Inventory on Hand = period_days / turnover (NaN if 0 turnover)."""
    if np.ndim(turnover) == 0:
        t_val = float(turnover)
        return float(period_days) / t_val if t_val > 0.0 else float("nan")

    t_arr = np.asarray(turnover, dtype=float)
    return np.where(t_arr > 0.0, period_days / np.where(t_arr > 0.0, t_arr, 1.0), np.nan)


def compute_executive_kpis(
    sales_df: pd.DataFrame,
    current_inventory_df: pd.DataFrame,
    inventory_history_df: pd.DataFrame | None = None,
) -> ExecutiveKPIs:
    """Compute overall business KPIs from cleaned sales and inventory DataFrames.

    Args:
        sales_df: Cleaned sales DataFrame (`sales_cleaned`).
        current_inventory_df: Active stock DataFrame (`current_inventory`).
        inventory_history_df: Optional full inventory history used to compute
            average stock cost over time; falls back to active stock cost if omitted.

    Returns:
        Populated `ExecutiveKPIs` dataclass.

    Raises:
        ValueError: If `sales_df` is empty.
    """
    if sales_df.empty:
        raise ValueError("Cannot compute KPIs from an empty sales DataFrame.")

    min_date = pd.to_datetime(sales_df["Transaction Date"]).min()
    max_date = pd.to_datetime(sales_df["Transaction Date"]).max()
    period_days = max(int((max_date - min_date).days) + 1, 1)

    is_return = sales_df["Is Return"].astype(bool)
    net_revenue = float(sales_df["Sales Amount"].sum())
    gross_sales_revenue = float(sales_df.loc[~is_return, "Sales Amount"].sum())
    return_value = float(abs(sales_df.loc[is_return, "Sales Amount"].sum()))
    total_cogs = float(sales_df["Cogs"].sum())
    gross_profit = float(sales_df["gross_profit"].sum())
    total_transactions = int(sales_df["Number of Transactions"].sum())
    net_units_sold = float(sales_df["Qty Sold"].sum())
    return_rows = int(is_return.sum())

    active_stock_units = int(current_inventory_df["Qty on hand"].sum())
    active_stock_cost = float(current_inventory_df["Cost of Stocks"].sum())
    active_stock_retail_value = float(current_inventory_df["Stocks Selling Amount"].sum())

    if inventory_history_df is not None and not inventory_history_df.empty:
        # Weight historical inventory cost by snapshot duration for true avg stock value.
        weights = inventory_history_df["snapshot_duration_days"].clip(lower=1)
        daily_total_cost = (
            (inventory_history_df["Cost of Stocks"] * weights).sum() / period_days
        )
        avg_inventory_cost = float(daily_total_cost)
    else:
        avg_inventory_cost = active_stock_cost

    annualized_cogs = total_cogs * (365.0 / period_days)
    turnover = float(calculate_inventory_turnover(annualized_cogs, avg_inventory_cost))

    return ExecutiveKPIs(
        period_days=period_days,
        net_revenue=round(net_revenue, 2),
        gross_sales_revenue=round(gross_sales_revenue, 2),
        return_value=round(return_value, 2),
        total_cogs=round(total_cogs, 2),
        gross_profit=round(gross_profit, 2),
        gross_margin_pct=round(float(calculate_gross_margin_pct(gross_profit, net_revenue)), 2),
        total_transactions=total_transactions,
        net_units_sold=round(net_units_sold, 2),
        avg_transaction_value=round(
            calculate_average_transaction_value(net_revenue, total_transactions), 2
        ),
        return_rate_pct=round(float(calculate_return_rate_pct(return_rows, len(sales_df))), 2),
        active_stock_units=active_stock_units,
        active_stock_cost=round(active_stock_cost, 2),
        active_stock_retail_value=round(active_stock_retail_value, 2),
        annualized_inventory_turnover=round(turnover, 2),
    )
