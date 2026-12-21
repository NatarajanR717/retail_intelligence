"""Reusable Matplotlib/Seaborn charts and business report generation."""

from pathlib import Path

from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import seaborn as sns

from src.data_loader import DEFAULT_PROJECT_ROOT, DataPaths
from src.inventory_analysis import (
    classify_product_movement,
    get_dead_stock_items,
    get_inventory_turnover_by_group,
    get_reorder_recommendations,
    get_stock_health_summary,
)
from src.metrics import compute_executive_kpis
from src.sales_analysis import (
    get_category_performance,
    get_daily_sales_trend,
    get_monthly_sales_trend,
    get_sales_type_performance,
    get_store_performance,
)


DEFAULT_REPORTS_DIR = DEFAULT_PROJECT_ROOT / "reports"
PALETTE = ("#1f4e79", "#2e8b57", "#d95f02", "#7570b3", "#e7298a")


def _currency_formatter(value: float, _pos: int) -> str:
    """Format axis ticks into compact dollar strings ($1.5M, $250K, $80)."""
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1_000_000:
        return f"{sign}${abs_val / 1_000_000:.1f}M"
    if abs_val >= 1_000:
        return f"{sign}${abs_val / 1_000:.0f}K"
    return f"{sign}${abs_val:.0f}"


def _style_axes(
    ax: plt.Axes,
    title: str,
    xlabel: str = "",
    ylabel: str = "",
    currency_axis: str | None = None,
) -> None:
    """Apply consistent typography, gridlines, spine removal, and currency format."""
    sns.set_theme(style="whitegrid")
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    formatter = FuncFormatter(_currency_formatter)
    if currency_axis == "x":
        ax.xaxis.set_major_formatter(formatter)
    elif currency_axis == "y":
        ax.yaxis.set_major_formatter(formatter)


def save_figure(fig: Figure, output_path: Path, dpi: int = 150) -> Path:
    """Persist a Matplotlib Figure to disk and close it to free memory."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return output_path


def plot_monthly_sales_trend(monthly_df: pd.DataFrame) -> Figure:
    """Line chart of monthly Net Revenue and Gross Profit, highlighting partial months."""
    fig, ax = plt.subplots(figsize=(11, 5))
    x = np.arange(len(monthly_df))

    ax.plot(
        x,
        monthly_df["net_revenue"],
        marker="o",
        linewidth=2.4,
        color=PALETTE[0],
        label="Net Revenue",
    )
    ax.plot(
        x,
        monthly_df["gross_profit"],
        marker="s",
        linewidth=2.2,
        color=PALETTE[1],
        label="Gross Profit",
    )

    partial = monthly_df[monthly_df["is_partial_month"]]
    if not partial.empty:
        ax.scatter(
            partial.index,
            partial["net_revenue"],
            s=110,
            facecolors="none",
            edgecolors=PALETTE[2],
            linewidths=2,
            zorder=5,
            label="Partial / Holiday-Shortened Month",
        )

    ax.set_xticks(x)
    ax.set_xticklabels(monthly_df["year_month"], rotation=35, ha="right")
    _style_axes(
        ax,
        "Monthly Net Revenue & Gross Profit Trend",
        xlabel="Month",
        ylabel="Amount ($)",
        currency_axis="y",
    )
    ax.legend(frameon=True)
    fig.tight_layout()
    return fig


def plot_daily_sales_trend(daily_df: pd.DataFrame) -> Figure:
    """Line chart of daily Net Revenue overlaid with a 7-day rolling average."""
    fig, ax = plt.subplots(figsize=(11, 4.8))
    dates = pd.to_datetime(daily_df["Transaction Date"])

    ax.plot(
        dates,
        daily_df["net_revenue"],
        color="#9ecae1",
        linewidth=1.0,
        alpha=0.85,
        label="Daily Net Revenue",
    )
    ax.plot(
        dates,
        daily_df["rolling_7d_revenue"],
        color=PALETTE[0],
        linewidth=2.3,
        label="7-Day Rolling Average",
    )

    _style_axes(
        ax,
        "Daily Sales Trend with 7-Day Rolling Average",
        xlabel="Transaction Date",
        ylabel="Net Revenue ($)",
        currency_axis="y",
    )
    ax.legend(frameon=True)
    fig.tight_layout()
    return fig


def plot_top_categories_bar(category_df: pd.DataFrame, top_n: int = 10) -> Figure:
    """Horizontal bar chart of top product categories by Net Revenue."""
    top = category_df.head(top_n).sort_values("net_revenue", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 5.5))

    bars = ax.barh(top.iloc[:, 0], top["net_revenue"], color=PALETTE[0])
    for bar, margin in zip(bars, top["gross_margin_pct"]):
        width = bar.get_width()
        ax.text(
            width,
            bar.get_y() + bar.get_height() / 2,
            f"  ${width / 1_000:,.0f}K ({margin:.1f}% GM)",
            va="center",
            fontsize=8.5,
        )

    ax.set_xlim(0, float(top["net_revenue"].max()) * 1.24)
    _style_axes(
        ax,
        f"Top {len(top)} Product Categories by Net Revenue",
        xlabel="Net Revenue ($)",
        currency_axis="x",
    )
    fig.tight_layout()
    return fig


def plot_store_performance_bar(store_df: pd.DataFrame, top_n: int = 10) -> Figure:
    """Side-by-side horizontal bar chart of Top N vs Bottom N stores."""
    top_stores = store_df.head(top_n).sort_values("net_revenue", ascending=True)
    bottom_stores = store_df.tail(top_n).sort_values("net_revenue", ascending=True)

    fig, (ax_top, ax_bot) = plt.subplots(1, 2, figsize=(13, 5.2), sharex=True)

    ax_top.barh(top_stores["Store"], top_stores["net_revenue"], color=PALETTE[1])
    _style_axes(
        ax_top,
        f"Top {len(top_stores)} Stores (Net Revenue)",
        xlabel="Net Revenue ($)",
        currency_axis="x",
    )

    ax_bot.barh(bottom_stores["Store"], bottom_stores["net_revenue"], color=PALETTE[2])
    _style_axes(
        ax_bot,
        f"Bottom {len(bottom_stores)} Stores (Net Revenue)",
        xlabel="Net Revenue ($)",
        currency_axis="x",
    )

    fig.tight_layout()
    return fig


def plot_sales_type_margin_bar(sales_type_df: pd.DataFrame) -> Figure:
    """Bar chart comparing Gross Margin % across pricing/sales types."""
    df = sales_type_df.sort_values("gross_margin_pct", ascending=False)
    colors = [PALETTE[1] if val >= 0 else "#c0392b" for val in df["gross_margin_pct"]]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    bars = ax.bar(df["Sales Type"], df["gross_margin_pct"], color=colors)
    ax.axhline(0, color="#333333", linewidth=1.0)

    for bar, val in zip(bars, df["gross_margin_pct"]):
        offset = 2.5 if val >= 0 else -5.5
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + offset,
            f"{val:.1f}%",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )

    ax.set_ylim(min(float(df["gross_margin_pct"].min()) - 12, -15), 60)
    _style_axes(
        ax,
        "Gross Margin % by Sales Type (Full Price vs Markdowns & Clearance)",
        xlabel="Sales Type",
        ylabel="Gross Margin (%)",
    )
    fig.tight_layout()
    return fig


def plot_sale_amount_histogram(sales_df: pd.DataFrame) -> Figure:
    """Histogram of non-return transaction amounts (capped at 99th percentile)."""
    amounts = sales_df.loc[~sales_df["Is Return"], "Sales Amount"].to_numpy()
    p99 = float(np.percentile(amounts, 99))
    clipped = amounts[amounts <= p99]

    mean_val = float(np.mean(amounts))
    median_val = float(np.median(amounts))

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    sns.histplot(clipped, bins=35, kde=True, color=PALETTE[0], ax=ax)

    ax.axvline(mean_val, color=PALETTE[2], linestyle="--", linewidth=2, label=f"Mean: ${mean_val:.2f}")
    ax.axvline(median_val, color=PALETTE[1], linestyle="-", linewidth=2, label=f"Median: ${median_val:.2f}")

    _style_axes(
        ax,
        f"Non-Return Sale Amount Distribution (<=99th Pct: ${p99:.0f}; Max: ${amounts.max():,.0f})",
        xlabel="Sale Amount ($)",
        ylabel="Transaction Count",
        currency_axis="x",
    )
    ax.legend(frameon=True)
    fig.tight_layout()
    return fig


def plot_division_revenue_donut(division_df: pd.DataFrame) -> Figure:
    """Donut chart of Net Revenue share across the 3 Product Divisions."""
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    wedges, texts, autotexts = ax.pie(
        division_df["net_revenue"],
        labels=division_df["Product Division"],
        autopct="%1.1f%%",
        startangle=140,
        colors=list(PALETTE[: len(division_df)]),
        wedgeprops={"width": 0.45, "edgecolor": "white", "linewidth": 2},
        pctdistance=0.77,
    )
    for autotext in autotexts:
        autotext.set_color("white")
        autotext.set_fontweight("bold")

    total_rev = float(division_df["net_revenue"].sum())
    ax.text(
        0,
        0,
        f"Net Revenue\n${total_rev / 1_000_000:.2f}M",
        ha="center",
        va="center",
        fontsize=11,
        fontweight="bold",
    )
    ax.set_title("Net Revenue Share by Product Division", fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    return fig


def plot_inventory_health_and_turnover(
    stock_health_df: pd.DataFrame, turnover_df: pd.DataFrame
) -> Figure:
    """Two-panel inventory chart: active stock health buckets & division turnover."""
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(13, 5))

    health = stock_health_df.sort_values("sku_store_count", ascending=True)
    bars_l = ax_left.barh(health["stock_health_bucket"], health["sku_store_count"], color=PALETTE[0])
    for bar, share in zip(bars_l, health["share_pct"]):
        w = bar.get_width()
        ax_left.text(w, bar.get_y() + bar.get_height() / 2, f"  {int(w):,} ({share:.1f}%)", va="center", fontsize=8.5)
    ax_left.set_xlim(0, float(health["sku_store_count"].max()) * 1.28)
    _style_axes(
        ax_left,
        "Active Store x SKU Stock Health",
        xlabel="Store x SKU Count",
    )

    turn = turnover_df.sort_values("annualized_turnover", ascending=True)
    bars_r = ax_right.barh(turn.iloc[:, 0], turn["annualized_turnover"], color=PALETTE[1])
    for bar, days in zip(bars_r, turn["days_of_inventory"]):
        w = bar.get_width()
        ax_right.text(w, bar.get_y() + bar.get_height() / 2, f"  {w:.2f}x ({days:.0f}d)", va="center", fontsize=8.5)
    ax_right.set_xlim(0, float(turn["annualized_turnover"].max()) * 1.28)
    _style_axes(
        ax_right,
        "Annualized Inventory Turnover by Division",
        xlabel="Turnover Ratio (x per year)",
    )

    fig.tight_layout()
    return fig


def plot_stockout_risk_bar(reorder_df: pd.DataFrame) -> Figure:
    """Horizontal bar chart of active Store x SKU pairs by stock-out risk tier."""
    risk_counts = (
        reorder_df.groupby("stockout_risk", as_index=False)
        .agg(pair_count=("Product No", "count"))
        .sort_values("pair_count", ascending=True)
    )
    color_map = {
        "Critical (Out of Stock)": "#c0392b",
        "Critical (Negative Stock)": "#922b21",
        "High Risk (<=14d)": PALETTE[2],
        "Medium Risk (15-30d)": "#f1c40f",
        "No Demand (Dead Stock)": "#7f8c8d",
        "Healthy (>30d)": PALETTE[1],
    }
    colors = [color_map.get(r, PALETTE[0]) for r in risk_counts["stockout_risk"]]

    fig, ax = plt.subplots(figsize=(10, 4.8))
    bars = ax.barh(risk_counts["stockout_risk"], risk_counts["pair_count"], color=colors)
    for bar in bars:
        w = bar.get_width()
        ax.text(w, bar.get_y() + bar.get_height() / 2, f"  {int(w):,}", va="center", fontsize=9)
    ax.set_xlim(0, float(risk_counts["pair_count"].max()) * 1.15)
    _style_axes(
        ax,
        "Active Assortment Stock-Out Risk Breakdown (22,701 Store x SKU Pairs)",
        xlabel="Store x SKU Count",
    )
    fig.tight_layout()
    return fig


def generate_business_report_files(
    paths: DataPaths | None = None,
    reports_dir: Path | None = None,
) -> list[Path]:
    """Generate all Phase 5 PNG charts, CSV action lists, and Markdown report."""
    active_paths = paths if paths is not None else DataPaths()
    out_dir = reports_dir if reports_dir is not None else DEFAULT_REPORTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    sales_df = pd.read_csv(
        active_paths.processed_dir / "sales_cleaned.csv",
        parse_dates=["Transaction Date"],
        low_memory=False,
    )
    current_inv_df = pd.read_csv(
        active_paths.processed_dir / "current_inventory.csv",
        parse_dates=["Start Date", "End Date", "effective_end_date"],
        low_memory=False,
    )
    inv_hist_df = pd.read_csv(
        active_paths.processed_dir / "inventory_cleaned.csv",
        low_memory=False,
    )
    summary_df = pd.read_csv(
        active_paths.processed_dir / "store_product_summary.csv",
        low_memory=False,
    )

    kpis = compute_executive_kpis(sales_df, current_inv_df, inv_hist_df)
    monthly_df = get_monthly_sales_trend(sales_df)
    daily_df = get_daily_sales_trend(sales_df)
    division_df = get_category_performance(sales_df, "Product Division")
    category_df = get_category_performance(sales_df, "Product Category")
    store_df = get_store_performance(sales_df)
    sales_type_df = get_sales_type_performance(sales_df)
    stock_health_df = get_stock_health_summary(current_inv_df)
    turnover_df = get_inventory_turnover_by_group(sales_df, current_inv_df, "Product Division")
    movement_df = classify_product_movement(summary_df)
    reorder_df = get_reorder_recommendations(summary_df)
    dead_stock_df = get_dead_stock_items(summary_df)

    chart_specs = [
        ("01_monthly_sales_trend.png", plot_monthly_sales_trend(monthly_df)),
        ("02_daily_sales_trend.png", plot_daily_sales_trend(daily_df)),
        ("03_top_categories.png", plot_top_categories_bar(category_df, top_n=10)),
        ("04_store_performance.png", plot_store_performance_bar(store_df, top_n=10)),
        ("05_sales_type_margins.png", plot_sales_type_margin_bar(sales_type_df)),
        ("06_sale_amount_histogram.png", plot_sale_amount_histogram(sales_df)),
        ("07_division_revenue_donut.png", plot_division_revenue_donut(division_df)),
        ("08_inventory_health_turnover.png", plot_inventory_health_and_turnover(stock_health_df, turnover_df)),
        ("09_stockout_risk.png", plot_stockout_risk_bar(reorder_df)),
    ]

    generated_paths: list[Path] = []
    for filename, fig in chart_specs:
        generated_paths.append(save_figure(fig, out_dir / filename))

    top_reorders = reorder_df[reorder_df["recommended_reorder_qty"] > 0].head(50)
    reorder_csv = out_dir / "top_50_reorder_recommendations.csv"
    top_reorders.to_csv(reorder_csv, index=False)
    generated_paths.append(reorder_csv)

    dead_csv = out_dir / "top_50_dead_stock.csv"
    dead_stock_df.head(50).to_csv(dead_csv, index=False)
    generated_paths.append(dead_csv)

    all_reorders = reorder_df[reorder_df["recommended_reorder_qty"] > 0]
    fast_count = int((movement_df["movement_class"] == "Fast Mover").sum())
    slow_count = int((movement_df["movement_class"] == "Slow Mover").sum())

    report_md = out_dir / "business_performance_report.md"
    report_lines = [
        "# Retail Sales & Inventory Intelligence — Business Performance Report",
        "",
        f"**Observation Window:** {kpis.period_days} days (`2025-06-01` to `2026-04-24`)",
        "",
        "## 1. Executive KPI Summary",
        f"- **Net Revenue:** ${kpis.net_revenue:,.2f} (Gross Sales ${kpis.gross_sales_revenue:,.2f} minus Returns ${kpis.return_value:,.2f})",
        f"- **Gross Profit & Margin:** ${kpis.gross_profit:,.2f} ({kpis.gross_margin_pct:.2f}%)",
        f"- **Total Transactions & ATV:** {kpis.total_transactions:,} transactions | ${kpis.avg_transaction_value:.2f} avg transaction value",
        f"- **Return Rate:** {kpis.return_rate_pct:.2f}%",
        f"- **Active Stock Value:** {kpis.active_stock_units:,} units (${kpis.active_stock_cost:,.2f} cost / ${kpis.active_stock_retail_value:,.2f} retail)",
        f"- **Annualized Inventory Turnover:** {kpis.annualized_inventory_turnover:.2f}x",
        "",
        "## 2. Key Business Insights",
        f"- **Top Division:** {division_df.iloc[0]['Product Division']} drives {division_df.iloc[0]['revenue_share_pct']:.2f}% of net revenue (${division_df.iloc[0]['net_revenue']:,.2f}) at {division_df.iloc[0]['gross_margin_pct']:.2f}% margin and {turnover_df.iloc[0]['annualized_turnover']:.2f}x turnover.",
        f"- **Top Store:** {store_df.iloc[0]['Store']} (${store_df.iloc[0]['net_revenue']:,.2f}, {store_df.iloc[0]['gross_margin_pct']:.2f}% margin); **Lowest Store:** {store_df.iloc[-1]['Store']} (${store_df.iloc[-1]['net_revenue']:,.2f}, {store_df.iloc[-1]['return_rate_pct']:.2f}% return rate).",
        f"- **Pricing Alert:** Full Price earns {sales_type_df.loc[sales_type_df['Sales Type'] == 'Full Price', 'gross_margin_pct'].iloc[0]:.2f}% margin, whereas Markdown Tier 2 ({sales_type_df.loc[sales_type_df['Sales Type'] == 'Markdown Tier 2', 'gross_margin_pct'].iloc[0]:.2f}%) and Clearance ({sales_type_df.loc[sales_type_df['Sales Type'] == 'Clearance', 'gross_margin_pct'].iloc[0]:.2f}%) sell below cost.",
        f"- **Movement Speed (2,326 SKUs):** {fast_count:,} Fast Movers vs {slow_count:,} Slow Movers.",
        f"- **Immediate Replenishment Need:** {len(all_reorders):,} active Store x SKU pairs require {int(all_reorders['recommended_reorder_qty'].sum()):,} reorder units (${float(all_reorders['estimated_reorder_cost'].sum()):,.2f} est. cost).",
        f"- **Dead Stock Capital Tied Up:** {len(dead_stock_df):,} Store x SKU pairs with zero sales hold ${float(dead_stock_df['cost_of_stocks'].sum()):,.2f} in inventory cost.",
        "",
        "## 3. Generated Charts",
    ]
    for filename, _ in chart_specs:
        report_lines.append(f"- `{filename}`")

    report_md.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    generated_paths.append(report_md)
    return generated_paths


if __name__ == "__main__":
    plt.switch_backend("Agg")
    paths_written = generate_business_report_files()
    print(f"[Phase 5] Generated {len(paths_written)} report files:")
    for p in paths_written:
        print(f"  - {p}")
