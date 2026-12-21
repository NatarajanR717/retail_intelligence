"""Streamlit Dashboard for the Retail Sales & Inventory Intelligence System."""

import utils.session
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from src.data_loader import DataPaths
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
    get_product_ranking,
    get_sales_type_performance,
    get_store_performance,
)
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
)


st.set_page_config(
    page_title="Retail Sales & Inventory Intelligence",
    page_icon="📊",
    layout="wide",
)


@st.cache_data(show_spinner="Loading cleaned retail datasets...")
def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load processed sales, current inventory, and merged summary tables."""
    processed_dir = DataPaths().processed_dir
    required = (
        processed_dir / "sales_cleaned.csv",
        processed_dir / "current_inventory.csv",
        processed_dir / "store_product_summary.csv",
    )
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        raise FileNotFoundError(
            "Processed datasets are missing. Run `python -m src.data_cleaner` first:\n"
            + "\n".join(missing)
        )

    sales_df = pd.read_csv(
        processed_dir / "sales_cleaned.csv",
        parse_dates=["Transaction Date"],
        low_memory=False,
    )
    current_inv_df = pd.read_csv(
        processed_dir / "current_inventory.csv",
        parse_dates=["Start Date", "End Date", "effective_end_date"],
        low_memory=False,
    )
    summary_df = pd.read_csv(
        processed_dir / "store_product_summary.csv",
        parse_dates=["first_sale_date", "last_sale_date", "stock_start_date"],
        low_memory=False,
    )
    return sales_df, current_inv_df, summary_df


def apply_dimension_filters(
    df: pd.DataFrame,
    stores: list[str],
    divisions: list[str],
    categories: list[str],
    product_query: str,
) -> pd.DataFrame:
    """Filter any DataFrame containing Store and product hierarchy columns."""
    mask = pd.Series(True, index=df.index)
    if stores:
        mask &= df["Store"].isin(stores)
    if divisions:
        mask &= df["Product Division"].isin(divisions)
    if categories:
        mask &= df["Product Category"].isin(categories)
    if product_query.strip():
        q = product_query.strip()
        mask &= (
            df["Product No"].astype(str).str.contains(q, case=False, na=False)
            | df["Product Description"].astype(str).str.contains(q, case=False, na=False)
        )
    return df.loc[mask].copy()


def render_chart(fig: plt.Figure) -> None:
    """Render a Matplotlib Figure in Streamlit and immediately close it."""
    st.pyplot(fig)
    plt.close(fig)


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame to UTF-8 CSV bytes for download buttons."""
    return df.to_csv(index=False).encode("utf-8")


def build_filtered_markdown_report(
    kpis,
    sales_count: int,
    reorder_count: int,
    reorder_cost: float,
    dead_stock_count: int,
    dead_stock_cost: float,
) -> str:
    """Generate a concise Markdown summary reflecting current dashboard filters."""
    return "\n".join(
        [
            "# Retail Sales & Inventory Intelligence — Filtered Report",
            "",
            f"- **Filtered Sales Records:** {sales_count:,}",
            f"- **Observation Window:** {kpis.period_days} days",
            f"- **Net Revenue:** ${kpis.net_revenue:,.2f}",
            f"- **Gross Profit & Margin:** ${kpis.gross_profit:,.2f} ({kpis.gross_margin_pct:.2f}%)",
            f"- **Transactions & Avg Transaction Value:** {kpis.total_transactions:,} | ${kpis.avg_transaction_value:.2f}",
            f"- **Return Rate:** {kpis.return_rate_pct:.2f}%",
            f"- **Active Stock Units & Cost:** {kpis.active_stock_units:,} units | ${kpis.active_stock_cost:,.2f}",
            f"- **Annualized Inventory Turnover:** {kpis.annualized_inventory_turnover:.2f}x",
            f"- **Items Needing Reorder:** {reorder_count:,} (${reorder_cost:,.2f} est. cost)",
            f"- **Dead Stock Items (Zero Sales):** {dead_stock_count:,} (${dead_stock_cost:,.2f} tied-up cost)",
            "",
        ]
    )


def main() -> None:
    """Render the interactive Retail Sales & Inventory Intelligence dashboard."""
    st.title("Retail Sales & Inventory Intelligence System")
    st.caption(
        "Interactive analytics across 40 storefronts and 2,326 SKUs "
        "(Customer behavior metrics omitted as dataset contains no customer IDs)."
    )

    try:
        sales_df, current_inv_df, summary_df = load_dashboard_data()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()

    # --- Sidebar Filters ---
    st.sidebar.header("Dashboard Filters")
    min_date = sales_df["Transaction Date"].min().date()
    max_date = sales_df["Transaction Date"].max().date()
    selected_dates = st.sidebar.date_input(
        "Transaction Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
        start_date, end_date = selected_dates
    else:
        start_date, end_date = min_date, max_date

    all_stores = sorted(sales_df["Store"].dropna().unique())
    selected_stores = st.sidebar.multiselect("Stores", options=all_stores)

    all_divisions = sorted(sales_df["Product Division"].dropna().unique())
    selected_divisions = st.sidebar.multiselect("Product Divisions", options=all_divisions)

    cat_source = (
        sales_df[sales_df["Product Division"].isin(selected_divisions)]
        if selected_divisions
        else sales_df
    )
    all_categories = sorted(cat_source["Product Category"].dropna().unique())
    selected_categories = st.sidebar.multiselect("Product Categories", options=all_categories)

    all_sales_types = sorted(sales_df["Sales Type"].dropna().unique())
    selected_sales_types = st.sidebar.multiselect("Sales Types", options=all_sales_types)

    product_query = st.sidebar.text_input(
        "Search Product No or Description",
        placeholder="e.g. PROD-140871 or Retro Legend",
    )

    # Apply filters to Sales
    sales_filtered = apply_dimension_filters(
        sales_df, selected_stores, selected_divisions, selected_categories, product_query
    )
    sales_filtered = sales_filtered[
        (sales_filtered["Transaction Date"].dt.date >= start_date)
        & (sales_filtered["Transaction Date"].dt.date <= end_date)
    ]
    if selected_sales_types:
        sales_filtered = sales_filtered[
            sales_filtered["Sales Type"].isin(selected_sales_types)
        ]

    # Apply dimension filters to Inventory & Summary
    inv_filtered = apply_dimension_filters(
        current_inv_df, selected_stores, selected_divisions, selected_categories, product_query
    )
    summary_filtered = apply_dimension_filters(
        summary_df, selected_stores, selected_divisions, selected_categories, product_query
    )

    if sales_filtered.empty:
        st.warning("No sales records match the current filter selection. Try broadening your filters.")
        st.stop()

    # --- Executive KPI Cards ---
    kpis = compute_executive_kpis(sales_filtered, inv_filtered)
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Net Revenue", f"${kpis.net_revenue:,.0f}", f"{kpis.gross_margin_pct:.1f}% GM")
    col2.metric("Gross Profit", f"${kpis.gross_profit:,.0f}", f"COGS ${kpis.total_cogs:,.0f}")
    col3.metric("Transactions", f"{kpis.total_transactions:,}", f"${kpis.avg_transaction_value:.2f} ATV")
    col4.metric("Return Rate", f"{kpis.return_rate_pct:.2f}%", f"${kpis.return_value:,.0f} returned")
    col5.metric(
        "Active Stock",
        f"{kpis.active_stock_units:,} units",
        f"{kpis.annualized_inventory_turnover:.2f}x turnover",
    )

    st.divider()
    sales_tab, inventory_tab, downloads_tab = st.tabs(
        ["Sales Dashboard", "Inventory Dashboard", "Reports & Downloads"]
    )

    # --- Tab 1: Sales Dashboard ---
    with sales_tab:
        monthly_df = get_monthly_sales_trend(sales_filtered)
        daily_df = get_daily_sales_trend(sales_filtered)
        division_df = get_category_performance(sales_filtered, "Product Division")
        category_df = get_category_performance(sales_filtered, "Product Category")
        store_df = get_store_performance(sales_filtered)
        sales_type_df = get_sales_type_performance(sales_filtered)

        c1, c2 = st.columns(2)
        with c1:
            render_chart(plot_monthly_sales_trend(monthly_df))
        with c2:
            render_chart(plot_daily_sales_trend(daily_df))

        c3, c4 = st.columns(2)
        with c3:
            render_chart(plot_division_revenue_donut(division_df))
        with c4:
            render_chart(plot_sales_type_margin_bar(sales_type_df))

        c5, c6 = st.columns(2)
        with c5:
            render_chart(plot_top_categories_bar(category_df, top_n=10))
        with c6:
            render_chart(plot_sale_amount_histogram(sales_filtered))

        render_chart(plot_store_performance_bar(store_df, top_n=min(10, len(store_df))))

        st.subheader("Product Ranking (ABC Pareto Tiers)")
        rank_mode = st.radio(
            "Sort Order",
            options=["Best-Selling SKUs", "Worst-Selling SKUs"],
            horizontal=True,
        )
        ranked_products = get_product_ranking(
            sales_filtered, top_n=25, ascending=(rank_mode == "Worst-Selling SKUs")
        )
        st.dataframe(ranked_products, width="stretch", hide_index=True)

    # --- Tab 2: Inventory Dashboard ---
    with inventory_tab:
        if inv_filtered.empty or summary_filtered.empty:
            st.warning("No active inventory records match the selected Store/Product filters.")
        else:
            st.caption(
                "Reorder velocity & dead-stock flags reflect full-horizon SKU demand "
                "filtered by Store, Division, Category, and Product search."
            )
            p1, p2 = st.columns(2)
            threshold_days = p1.slider("Reorder Threshold (Days of Cover)", 7, 30, 14)
            target_days = p2.slider("Target Stock Cover (Days)", 14, 60, 30)

            stock_health_df = get_stock_health_summary(inv_filtered)
            turnover_df = get_inventory_turnover_by_group(
                sales_filtered, inv_filtered, "Product Division"
            )
            movement_df = classify_product_movement(summary_filtered)
            reorder_df = get_reorder_recommendations(
                summary_filtered,
                reorder_threshold_days=threshold_days,
                target_cover_days=target_days,
            )
            dead_stock_df = get_dead_stock_items(summary_filtered)

            render_chart(plot_inventory_health_and_turnover(stock_health_df, turnover_df))
            render_chart(plot_stockout_risk_bar(reorder_df))

            need_reorder = reorder_df[reorder_df["recommended_reorder_qty"] > 0]
            m1, m2, m3 = st.columns(3)
            m1.metric("Items Needing Reorder", f"{len(need_reorder):,}")
            m2.metric("Recommended Order Units", f"{int(need_reorder['recommended_reorder_qty'].sum()):,}")
            m3.metric("Estimated Reorder Cost", f"${float(need_reorder['estimated_reorder_cost'].sum()):,.2f}")

            st.subheader("Priority Reorder Recommendations")
            reorder_cols = [
                "Store",
                "Product No",
                "Product Description",
                "Product Category",
                "qty_on_hand",
                "avg_daily_units_sold",
                "days_of_supply",
                "stockout_risk",
                "recommended_reorder_qty",
                "estimated_reorder_cost",
            ]
            st.dataframe(need_reorder[reorder_cols].head(100), width="stretch", hide_index=True)

            st.subheader("Dead Stock (Active Inventory with Zero Sales)")
            st.dataframe(dead_stock_df.head(100), width="stretch", hide_index=True)

            st.subheader("SKU Movement Speed (Fast / Moderate / Slow)")
            st.dataframe(movement_df.head(100), width="stretch", hide_index=True)

    # --- Tab 3: Reports & Downloads ---
    with downloads_tab:
        st.subheader("Export Filtered Analytics Reports")
        store_export = get_store_performance(sales_filtered)
        if not summary_filtered.empty:
            reorder_export = get_reorder_recommendations(summary_filtered)
            need_reorder_export = reorder_export[reorder_export["recommended_reorder_qty"] > 0]
            dead_export = get_dead_stock_items(summary_filtered)
        else:
            need_reorder_export = pd.DataFrame()
            dead_export = pd.DataFrame()

        md_report = build_filtered_markdown_report(
            kpis=kpis,
            sales_count=len(sales_filtered),
            reorder_count=len(need_reorder_export),
            reorder_cost=float(need_reorder_export["estimated_reorder_cost"].sum())
            if not need_reorder_export.empty
            else 0.0,
            dead_stock_count=len(dead_export),
            dead_stock_cost=float(dead_export["cost_of_stocks"].sum())
            if not dead_export.empty
            else 0.0,
        )

        d1, d2 = st.columns(2)
        with d1:
            st.download_button(
                "Download Filtered Sales (CSV)",
                data=to_csv_bytes(sales_filtered),
                file_name="filtered_sales_report.csv",
                mime="text/csv",
            )
            st.download_button(
                "Download Store Performance (CSV)",
                data=to_csv_bytes(store_export),
                file_name="store_performance_report.csv",
                mime="text/csv",
            )
        with d2:
            st.download_button(
                "Download Reorder Recommendations (CSV)",
                data=to_csv_bytes(need_reorder_export),
                file_name="reorder_recommendations.csv",
                mime="text/csv",
                disabled=need_reorder_export.empty,
            )
            st.download_button(
                "Download Dead Stock List (CSV)",
                data=to_csv_bytes(dead_export),
                file_name="dead_stock_report.csv",
                mime="text/csv",
                disabled=dead_export.empty,
            )

        st.download_button(
            "Download Executive Summary (Markdown)",
            data=md_report.encode("utf-8"),
            file_name="executive_summary_report.md",
            mime="text/markdown",
        )
        st.markdown(md_report)


if __name__ == "__main__":
    main()
