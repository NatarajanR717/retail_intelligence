"""Phase 3: Exploratory Data Analysis (EDA).

Performs NumPy statistical analysis and Pandas aggregations across cleaned
sales, active inventory, and merged Store x Product datasets.
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import DataPaths


def load_processed_csv(file_path: Path, parse_dates: list[str] | None = None) -> pd.DataFrame:
    """Load a processed CSV file or fail clearly if Phase 2 has not been run."""
    if not file_path.is_file():
        raise FileNotFoundError(
            f"Processed file not found: {file_path}. "
            "Run `python -m src.data_cleaner` first."
        )
    return pd.read_csv(file_path, parse_dates=parse_dates, low_memory=False)


def safe_pct(numerator: pd.Series | np.ndarray, denominator: pd.Series | np.ndarray) -> np.ndarray:
    """Compute percentage safely using NumPy, returning 0.0 when denominator is 0."""
    num = np.asarray(numerator, dtype=float)
    den = np.asarray(denominator, dtype=float)
    return np.where(den != 0, (num / den) * 100.0, 0.0)


def print_section(title: str) -> None:
    """Print a consistent section header."""
    print(f"\n{'=' * 75}\n{title}\n{'=' * 75}")


def analyze_numpy_distributions(
    sales_df: pd.DataFrame, current_inv_df: pd.DataFrame
) -> None:
    """Compute NumPy location, spread, percentile, and outlier diagnostics."""
    print_section("1. NUMPY STATISTICAL DISTRIBUTIONS")

    gross_sales = sales_df.loc[~sales_df["Is Return"], "Sales Amount"].to_numpy()
    stock_qty = current_inv_df["Qty on hand"].to_numpy()

    for label, arr in (
        ("Non-Return Sale Amount ($)", gross_sales),
        ("Current Stock Qty on Hand (units)", stock_qty),
    ):
        q25, median, q75, p90, p99 = np.percentile(arr, [25, 50, 75, 90, 99])
        iqr = q75 - q25
        upper_fence = q75 + 1.5 * iqr
        outlier_count = int(np.sum(arr > upper_fence))

        print(f"\n--- {label} ---")
        print(
            f"  count={len(arr):,} | mean={np.mean(arr):.2f} | std={np.std(arr):.2f} | "
            f"min={np.min(arr):.2f} | max={np.max(arr):.2f}"
        )
        print(
            f"  p25={q25:.2f} | median={median:.2f} | p75={q75:.2f} | "
            f"p90={p90:.2f} | p99={p99:.2f} | IQR_outliers(>{upper_fence:.2f})={outlier_count:,}"
        )


def analyze_temporal_trends(sales_df: pd.DataFrame) -> None:
    """Inspect monthly revenue, margin, return rates, and day-of-week patterns."""
    print_section("2. MONTHLY & DAY-OF-WEEK SALES TRENDS")

    df = sales_df.copy()
    df["year_month"] = df["Transaction Date"].dt.to_period("M").astype(str)
    df["day_of_week"] = df["Transaction Date"].dt.day_name()

    monthly = (
        df.groupby("year_month", as_index=False)
        .agg(
            active_days=("Transaction Date", "nunique"),
            rows=("Product No", "count"),
            transactions=("Number of Transactions", "sum"),
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rows=("Is Return", "sum"),
        )
        .sort_values("year_month")
    )
    monthly["margin_pct"] = np.round(
        safe_pct(monthly["gross_profit"], monthly["net_revenue"]), 2
    )
    monthly["return_rate_pct"] = np.round(
        safe_pct(monthly["return_rows"], monthly["rows"]), 2
    )
    monthly["mom_rev_growth_pct"] = (monthly["net_revenue"].pct_change() * 100).round(2)

    print("\n--- Monthly Trend ---")
    print(monthly.to_string(index=False))

    dow_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    daily_totals = df.groupby(["Transaction Date", "day_of_week"], as_index=False).agg(
        daily_revenue=("Sales Amount", "sum"),
        daily_transactions=("Number of Transactions", "sum"),
    )
    dow_summary = (
        daily_totals.groupby("day_of_week", as_index=False)
        .agg(
            days_count=("Transaction Date", "count"),
            avg_daily_revenue=("daily_revenue", "mean"),
            avg_daily_transactions=("daily_transactions", "mean"),
        )
        .set_index("day_of_week")
        .reindex(dow_order)
        .reset_index()
    )
    dow_summary["avg_daily_revenue"] = dow_summary["avg_daily_revenue"].round(2)
    dow_summary["avg_daily_transactions"] = dow_summary["avg_daily_transactions"].round(1)

    print("\n--- Average Daily Performance by Day of Week ---")
    print(dow_summary.to_string(index=False))


def analyze_product_performance(sales_df: pd.DataFrame) -> None:
    """Summarize division, sales type, top/bottom categories, and SKU performance."""
    print_section("3. PRODUCT, DIVISION & SALES TYPE PERFORMANCE")

    division_perf = (
        sales_df.groupby("Product Division", as_index=False)
        .agg(
            sku_count=("Product No", "nunique"),
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rows=("Is Return", "sum"),
            total_rows=("Is Return", "count"),
        )
        .sort_values("net_revenue", ascending=False)
    )
    division_perf["margin_pct"] = np.round(
        safe_pct(division_perf["gross_profit"], division_perf["net_revenue"]), 2
    )
    division_perf["return_rate_pct"] = np.round(
        safe_pct(division_perf["return_rows"], division_perf["total_rows"]), 2
    )
    print("\n--- By Product Division ---")
    print(division_perf.to_string(index=False))

    sales_type_perf = (
        sales_df.groupby("Sales Type", as_index=False)
        .agg(
            rows=("Product No", "count"),
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .sort_values("net_revenue", ascending=False)
    )
    sales_type_perf["margin_pct"] = np.round(
        safe_pct(sales_type_perf["gross_profit"], sales_type_perf["net_revenue"]), 2
    )
    print("\n--- By Sales Type ---")
    print(sales_type_perf.to_string(index=False))

    cat_perf = (
        sales_df.groupby("Product Category", as_index=False)
        .agg(
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .sort_values("net_revenue", ascending=False)
    )
    cat_perf["margin_pct"] = np.round(
        safe_pct(cat_perf["gross_profit"], cat_perf["net_revenue"]), 2
    )
    print("\n--- Top 10 Product Categories (by Net Revenue) ---")
    print(cat_perf.head(10).to_string(index=False))
    print("\n--- Bottom 5 Product Categories (by Net Revenue) ---")
    print(cat_perf.tail(5).to_string(index=False))

    sku_perf = (
        sales_df.groupby(["Product No", "Product Description"], as_index=False)
        .agg(
            net_qty=("Qty Sold", "sum"),
            net_revenue=("Sales Amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rows=("Is Return", "sum"),
        )
        .sort_values("net_revenue", ascending=False)
    )
    print("\n--- Top 10 SKUs (by Net Revenue) ---")
    print(sku_perf.head(10).to_string(index=False))
    print("\n--- Bottom 5 SKUs (by Net Revenue) ---")
    print(sku_perf.tail(5).to_string(index=False))


def analyze_store_performance(
    sales_df: pd.DataFrame, current_inv_df: pd.DataFrame
) -> None:
    """Compare store-level revenue, margin, returns, and current stock holdings."""
    print_section("4. STORE-WISE PERFORMANCE (40 STORES)")

    store_sales = sales_df.groupby("Store", as_index=False).agg(
        transactions=("Number of Transactions", "sum"),
        net_qty=("Qty Sold", "sum"),
        net_revenue=("Sales Amount", "sum"),
        gross_profit=("gross_profit", "sum"),
        return_rows=("Is Return", "sum"),
        total_rows=("Is Return", "count"),
    )
    store_inv = current_inv_df.groupby("Store", as_index=False).agg(
        active_skus=("Product No", "nunique"),
        current_qty_on_hand=("Qty on hand", "sum"),
        current_stock_cost=("Cost of Stocks", "sum"),
    )
    store_perf = pd.merge(store_sales, store_inv, on="Store", how="outer").sort_values(
        "net_revenue", ascending=False
    )
    store_perf["margin_pct"] = np.round(
        safe_pct(store_perf["gross_profit"], store_perf["net_revenue"]), 2
    )
    store_perf["return_rate_pct"] = np.round(
        safe_pct(store_perf["return_rows"], store_perf["total_rows"]), 2
    )

    print("\n--- Top 5 Stores (by Net Revenue) ---")
    print(store_perf.head(5).to_string(index=False))
    print("\n--- Bottom 5 Stores (by Net Revenue) ---")
    print(store_perf.tail(5).to_string(index=False))


def analyze_inventory_health(
    current_inv_df: pd.DataFrame, summary_df: pd.DataFrame
) -> None:
    """Inspect active stock status, stock-out/low-stock levels, and dead stock."""
    print_section("5. INVENTORY HEALTH & DEAD STOCK EXPLORATION")

    total_active_rows = len(current_inv_df)
    neg_count = int((current_inv_df["Qty on hand"] < 0).sum())
    zero_count = int((current_inv_df["Qty on hand"] == 0).sum())
    low_count = int(current_inv_df["Qty on hand"].between(1, 2).sum())
    healthy_count = int((current_inv_df["Qty on hand"] >= 3).sum())

    print(f"Active Store x SKU records: {total_active_rows:,}")
    print(f"  Negative stock (<0):  {neg_count:,} ({neg_count / total_active_rows * 100:.2f}%)")
    print(f"  Zero stock (==0):     {zero_count:,} ({zero_count / total_active_rows * 100:.2f}%)")
    print(f"  Low stock (1-2):      {low_count:,} ({low_count / total_active_rows * 100:.2f}%)")
    print(f"  Healthy stock (>=3):  {healthy_count:,} ({healthy_count / total_active_rows * 100:.2f}%)")

    status_mix = (
        current_inv_df.groupby("Stock Status", as_index=False)
        .agg(
            rows=("Product No", "count"),
            total_qty=("Qty on hand", "sum"),
            total_cost_value=("Cost of Stocks", "sum"),
            total_selling_value=("Stocks Selling Amount", "sum"),
        )
        .sort_values("total_cost_value", ascending=False)
    )
    print("\n--- Active Stock by Stock Status ---")
    print(status_mix.to_string(index=False))

    dead_stock = summary_df.loc[
        ~summary_df["has_sales_history"] & summary_df["has_active_stock_record"]
    ]
    print(
        f"\nDead Stock (Active Stock with 0 Sales History): {len(dead_stock):,} Store x SKU pairs | "
        f"Qty={dead_stock['qty_on_hand'].sum():,} | "
        f"Tied-up Cost=${dead_stock['cost_of_stocks'].sum():,.2f}"
    )
    dead_by_div = (
        dead_stock.groupby("Product Division", as_index=False)
        .agg(
            dead_sku_store_pairs=("Product No", "count"),
            qty_on_hand=("qty_on_hand", "sum"),
            tied_up_cost=("cost_of_stocks", "sum"),
        )
        .sort_values("tied_up_cost", ascending=False)
    )
    print(dead_by_div.to_string(index=False))

    print_section("6. CUSTOMER BEHAVIOR AVAILABILITY NOTE")
    print(
        "Dataset does NOT contain Customer ID or demographic columns. "
        "Per project policy, customer-level metrics are omitted rather than fabricated."
    )


def main() -> int:
    """Run Phase 3 Exploratory Data Analysis on cleaned datasets."""
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 160)

    paths = DataPaths()
    try:
        sales_df = load_processed_csv(
            paths.processed_dir / "sales_cleaned.csv",
            parse_dates=["Transaction Date"],
        )
        current_inv_df = load_processed_csv(
            paths.processed_dir / "current_inventory.csv",
            parse_dates=["Start Date", "End Date", "effective_end_date"],
        )
        summary_df = load_processed_csv(
            paths.processed_dir / "store_product_summary.csv",
            parse_dates=["first_sale_date", "last_sale_date", "stock_start_date"],
        )
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    analyze_numpy_distributions(sales_df, current_inv_df)
    analyze_temporal_trends(sales_df)
    analyze_product_performance(sales_df)
    analyze_store_performance(sales_df, current_inv_df)
    analyze_inventory_health(current_inv_df, summary_df)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
