"""
pages/5_Sales_Report.py
-----------------------
Daily Orders & Sales Analytics Dashboard.
Displays today's order counts, total sales (₹), pending & completed orders,
interactive sales charts (trend, category breakdown, top-selling items),
and complete daily/all-time order history.
"""

from __future__ import annotations

from datetime import date
import os
import pandas as pd
import streamlit as st

import database as db
from ui_utils import (
    apply_custom_css,
    configure_page,
    format_inr,
    render_sidebar_brand,
    require_auth,
)


def main() -> None:
    configure_page("Daily Sales Report", "📊")
    db.init_db(seed_sample_data=True)
    apply_custom_css()

    if "cart" not in st.session_state:
        st.session_state["cart"] = {}
    if os.environ.get("CAMPUSBITE_APP_RUNNER") != "1":
        render_sidebar_brand()

    if not require_auth(("admin",)):
        return

    st.markdown(
        """
        <div class="canteen-hero">
            <h1>📊 Daily Sales & Order Analytics</h1>
            <p>Track daily revenue in ₹, pending vs. completed orders, top-selling dishes, and full order history.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Date Selection
    col_date, col_info = st.columns([1.2, 2.8])
    with col_date:
        selected_date = st.date_input(
            "📅 Select Report Date",
            value=date.today(),
            max_value=date.today(),
        )
    target_date_str = selected_date.strftime("%Y-%m-%d")
    is_today = selected_date == date.today()
    date_label = "Today" if is_today else target_date_str

    with col_info:
        st.write("")
        st.info(
            f"Showing sales report for **{date_label} ({target_date_str})**. "
            "Cancelled orders are excluded from total sales revenue."
        )

    # Core Daily Metrics
    summary = db.get_daily_summary(target_date=target_date_str)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"Orders ({date_label})", summary["total_orders"])
    m2.metric(f"Total Sales ({date_label})", format_inr(summary["total_sales"]))
    m3.metric("Pending Orders", summary["pending_orders"])
    m4.metric("Completed Orders", summary["completed_orders"])

    # Secondary Status Breakdown
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Preparing", summary["preparing_orders"])
    s2.metric("Ready for Pickup", summary["ready_orders"])
    s3.metric("Cancelled", summary["cancelled_orders"])
    s4.metric("Completed Revenue", format_inr(summary["completed_sales"]))

    st.divider()

    # Charts Section
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("📈 14-Day Daily Sales Trend (₹)")
        trend_rows = db.get_sales_by_date(days=14)
        if trend_rows:
            df_trend = pd.DataFrame(trend_rows)
            df_trend = df_trend.rename(
                columns={"sale_date": "Date", "total_sales": "Sales (₹)"}
            )
            st.bar_chart(df_trend, x="Date", y="Sales (₹)", color="#E85D04")
        else:
            st.info("No sales trend data yet. Place orders to populate the chart.")

    with chart_col2:
        st.subheader(f"📂 Sales by Category ({date_label})")
        cat_rows = db.get_sales_by_category(target_date=target_date_str)
        if cat_rows:
            df_cat = pd.DataFrame(cat_rows).rename(
                columns={
                    "category": "Category",
                    "revenue": "Revenue (₹)",
                    "units_sold": "Units Sold",
                }
            )
            st.bar_chart(df_cat, x="Category", y="Revenue (₹)", color="#F48C06")
        else:
            st.info(f"No category sales recorded for {date_label} yet.")

    st.divider()

    # Top Selling Items & Daily Summary Table
    top_col, hist_col = st.columns([1, 1.4])

    with top_col:
        st.subheader(f"🏆 Top-Selling Items ({date_label})")
        top_items = db.get_top_selling_items(limit=10, target_date=target_date_str)
        if top_items:
            df_top = pd.DataFrame(top_items)[
                ["item_name", "category", "total_quantity", "total_revenue"]
            ].rename(
                columns={
                    "item_name": "Food Item",
                    "category": "Category",
                    "total_quantity": "Qty Sold",
                    "total_revenue": "Revenue (₹)",
                }
            )
            df_top["Revenue (₹)"] = df_top["Revenue (₹)"].map(format_inr)
            st.dataframe(df_top, width="stretch", hide_index=True)
        else:
            st.info(f"No items sold on {date_label} yet.")

    with hist_col:
        st.subheader(f"🧾 Orders Placed ({date_label})")
        daily_orders = db.get_daily_orders(target_date=target_date_str)
        if daily_orders:
            df_daily_raw = pd.DataFrame(daily_orders)[
                [
                    "order_id",
                    "customer_name",
                    "usn",
                    "total_items",
                    "total_amount",
                    "status",
                    "order_date",
                ]
            ].rename(
                columns={
                    "order_id": "Order ID",
                    "customer_name": "Student Name",
                    "usn": "USN",
                    "total_items": "Items",
                    "total_amount": "Amount (₹)",
                    "status": "Status",
                    "order_date": "Time",
                }
            )
            df_daily_display = df_daily_raw.copy()
            df_daily_display["Amount (₹)"] = df_daily_display["Amount (₹)"].map(format_inr)
            st.dataframe(df_daily_display, width="stretch", hide_index=True)
            st.download_button(
                "📥 Export Daily Orders (CSV)",
                data=df_daily_raw.to_csv(index=False).encode("utf-8"),
                file_name=f"canteen_daily_orders_{target_date_str}.csv",
                mime="text/csv",
                width="stretch",
            )
        else:
            st.info(f"No orders placed on {date_label} yet.")

    st.divider()

    # Complete Order History (All Dates)
    st.subheader("📚 Complete Order History (All Dates)")
    all_orders = db.get_all_orders()
    if all_orders:
        df_all_raw = pd.DataFrame(all_orders)[
            [
                "order_id",
                "customer_name",
                "usn",
                "total_items",
                "total_amount",
                "status",
                "order_date",
            ]
        ].rename(
            columns={
                "order_id": "Order ID",
                "customer_name": "Student Name",
                "usn": "USN",
                "total_items": "Items",
                "total_amount": "Total (₹)",
                "status": "Status",
                "order_date": "Order Date & Time",
            }
        )
        df_all_display = df_all_raw.copy()
        df_all_display["Total (₹)"] = df_all_display["Total (₹)"].map(format_inr)
        st.dataframe(df_all_display, width="stretch", hide_index=True)
        st.download_button(
            "📥 Export Complete Order History (CSV)",
            data=df_all_raw.to_csv(index=False).encode("utf-8"),
            file_name="canteen_full_order_history.csv",
            mime="text/csv",
        )
    else:
        st.info("No order history in database yet.")


if __name__ == "__main__" or True:
    main()
