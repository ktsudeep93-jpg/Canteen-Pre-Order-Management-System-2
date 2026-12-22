"""
app.py
------
Entry point and Home Dashboard for the CampusBite Canteen Pre-Order Management System.

Provides sidebar navigation across all six modules:
1. Home Dashboard
2. Food Menu
3. Place an Order
4. My Orders
5. Admin Order Management
6. Daily Sales Report
"""

from __future__ import annotations

import os
import pandas as pd
import streamlit as st

import database as db
from ui_utils import (
    apply_custom_css,
    configure_page,
    format_inr,
    render_sidebar_brand,
)


def render_home_dashboard() -> None:
    """Render the main Home Dashboard page."""
    st.markdown(
        """
        <div class="canteen-hero">
            <h1>🍽️ CampusBite — Canteen Pre-Order System</h1>
            <p>Pre-order your favorite campus meals online, skip long canteen queues, and pick up fresh food on time.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        summary = db.get_daily_summary()
        queue_info = db.get_queue_estimate()
        all_items = db.get_all_menu_items()
        available_items = [item for item in all_items if int(item["availability"]) == 1]
        categories = db.get_categories()
        today_orders = db.get_daily_orders()
    except Exception as exc:
        st.error(f"Could not load dashboard data: {exc}")
        return

    # Quick Action Buttons
    st.subheader("⚡ Quick Navigation")
    nav_col1, nav_col2, nav_col3, nav_col4 = st.columns(4)
    with nav_col1:
        if st.button("🍽️ Browse Food Menu", width="stretch"):
            st.switch_page("pages/1_Food_Menu.py")
    with nav_col2:
        if st.button("🛒 Place an Order", type="primary", width="stretch"):
            st.switch_page("pages/2_Place_Order.py")
    with nav_col3:
        if st.button("🧾 Track My Orders", width="stretch"):
            st.switch_page("pages/3_My_Orders.py")
    with nav_col4:
        if st.button("🛠️ Admin Orders", width="stretch"):
            st.switch_page("pages/4_Admin_Orders.py")

    st.divider()

    # Live Daily Metrics
    st.subheader("📊 Today's Canteen Snapshot")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Orders Today", summary["total_orders"])
    m2.metric("Sales Today", format_inr(summary["total_sales"]))
    m3.metric("Pending Orders", summary["pending_orders"])
    m4.metric("Completed Orders", summary["completed_orders"])

    # Live Kitchen Queue & Wait-Time Estimator
    q1, q2, q3 = st.columns(3)
    q1.info(f"⏳ **Active Kitchen Queue:** {queue_info['active_queue']} order(s)")
    q2.success(f"🔔 **Ready for Pickup:** {queue_info['ready']} order(s)")
    q3.warning(f"⏱️ **Est. Wait Time:** ~{queue_info['estimated_wait_mins']} mins")

    st.write("")

    # Menu Summary & How It Works
    col_left, col_right = st.columns([1.2, 1])

    with col_left:
        st.subheader("🍲 Menu Highlights")
        k1, k2, k3 = st.columns(3)
        k1.metric("Total Items", len(all_items))
        k2.metric("Available Now", len(available_items))
        k3.metric("Categories", len(categories))

        if available_items:
            preview_df = pd.DataFrame(available_items[:6])[
                ["item_name", "category", "price"]
            ].rename(
                columns={
                    "item_name": "Food Item",
                    "category": "Category",
                    "price": "Price (₹)",
                }
            )
            preview_df["Price (₹)"] = preview_df["Price (₹)"].map(format_inr)
            st.dataframe(preview_df, width="stretch", hide_index=True)

    with col_right:
        st.subheader("🚀 How Pre-Ordering Works")
        st.markdown(
            """
            1. **Explore the Menu** — Check live item availability and prices in ₹.
            2. **Build Your Cart** — Select multiple food items and quantities.
            3. **Enter Student Details** — Provide your Name & USN to confirm.
            4. **Get Your Order ID** — Receive an instant unique Order ID.
            5. **Track & Pick Up** — Watch status change from *Pending* → *Preparing* → *Ready for Pickup*.
            """
        )

    st.divider()

    # Recent Orders Today
    st.subheader("🕒 Recent Orders Placed Today")
    if today_orders:
        df_today = pd.DataFrame(today_orders[:8])[
            ["order_id", "customer_name", "usn", "total_items", "total_amount", "status", "order_date"]
        ].rename(
            columns={
                "order_id": "Order ID",
                "customer_name": "Student Name",
                "usn": "USN",
                "total_items": "Items",
                "total_amount": "Total (₹)",
                "status": "Status",
                "order_date": "Order Time",
            }
        )
        df_today["Total (₹)"] = df_today["Total (₹)"].map(format_inr)
        st.dataframe(df_today, width="stretch", hide_index=True)
    else:
        st.info("No orders have been placed today yet. Head to **Place an Order** to create the first one!")


def main() -> None:
    """Initialize DB, configure Streamlit multipage navigation, and run selected page."""
    configure_page("Home Dashboard", "🏠")
    db.init_db(seed_sample_data=True)
    apply_custom_css()
    os.environ["CAMPUSBITE_APP_RUNNER"] = "1"

    pages = [
        st.Page(render_home_dashboard, title="Home Dashboard", icon="🏠", default=True),
        st.Page("pages/1_Food_Menu.py", title="Food Menu", icon="🍽️"),
        st.Page("pages/2_Place_Order.py", title="Place an Order", icon="🛒"),
        st.Page("pages/3_My_Orders.py", title="My Orders", icon="🧾"),
        st.Page("pages/4_Admin_Orders.py", title="Admin Order Management", icon="🛠️"),
        st.Page("pages/5_Sales_Report.py", title="Daily Sales Report", icon="📊"),
    ]

    pg = st.navigation(pages)
    pg.run()
    # Render sidebar brand after pg.run() so live cart badge reflects any updates immediately
    render_sidebar_brand()


if __name__ == "__main__":
    main()
