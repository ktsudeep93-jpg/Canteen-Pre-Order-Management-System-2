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

import html
import os
import pandas as pd
import streamlit as st

import auth
import database as db
from ui_utils import (
    apply_custom_css,
    configure_page,
    format_inr,
    render_sidebar_brand,
    require_auth,
)


def render_home_dashboard() -> None:
    """Render the role-aware Home Dashboard page."""
    if not require_auth(("user", "admin")):
        return

    role = st.session_state.get("auth_role")
    auth_user = st.session_state.get("auth_user") or {}

    if role == "admin":
        st.markdown(
            """
            <div class="canteen-hero-admin">
                <h1>🛠️ CampusBite — Admin Dashboard</h1>
                <p>Monitor live canteen orders, manage daily menus, and review revenue analytics in real time.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        safe_name = html.escape(str(auth_user.get("name", "Student")))
        safe_usn = html.escape(str(auth_user.get("usn", "")))
        st.markdown(
            f"""
            <div class="canteen-hero">
                <h1>🍽️ CampusBite — Welcome, {safe_name}!</h1>
                <p>USN: {safe_usn} — Pre-order your favorite campus meals online and skip long canteen queues.</p>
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

    # Role-specific Quick Action Buttons
    st.subheader("⚡ Quick Navigation")
    if role == "admin":
        nav_col1, nav_col2, nav_col3 = st.columns(3)
        with nav_col1:
            if st.button("🍽️ Manage Food Menu", width="stretch"):
                st.switch_page("pages/1_Food_Menu.py")
        with nav_col2:
            if st.button("🛠️ Admin Order Queue", type="primary", width="stretch"):
                st.switch_page("pages/4_Admin_Orders.py")
        with nav_col3:
            if st.button("📊 Daily Sales Report", width="stretch"):
                st.switch_page("pages/5_Sales_Report.py")
    else:
        nav_col1, nav_col2, nav_col3 = st.columns(3)
        with nav_col1:
            if st.button("🍽️ Browse Food Menu", width="stretch"):
                st.switch_page("pages/1_Food_Menu.py")
        with nav_col2:
            if st.button("🛒 Place an Order", type="primary", width="stretch"):
                st.switch_page("pages/2_Place_Order.py")
        with nav_col3:
            if st.button("🧾 Track My Orders", width="stretch"):
                st.switch_page("pages/3_My_Orders.py")

    st.divider()

    # Role-specific Snapshot Metrics
    if role == "admin":
        st.subheader("📊 Today's Canteen Snapshot")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Orders Today", summary["total_orders"])
        m2.metric("Sales Today", format_inr(summary["total_sales"]))
        m3.metric("Pending Orders", summary["pending_orders"])
        m4.metric("Completed Orders", summary["completed_orders"])
    else:
        st.subheader("⏱️ Live Kitchen Queue Status")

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

    # Recent Orders (Admin sees all today's orders; Student sees their own recent orders)
    if role == "admin":
        st.subheader("🕒 Recent Orders Placed Today")
        display_orders = today_orders[:8]
    else:
        st.subheader(f"🧾 Your Recent Orders ({auth_user.get('usn', '')})")
        display_orders = db.get_orders_by_usn(auth_user.get("usn", ""))[:5]

    if display_orders:
        df_today = pd.DataFrame(display_orders)[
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
        st.info("No orders found yet. Head to **Place an Order** to create one!")


def main() -> None:
    """Initialize DB & Auth store, build role-based navigation, and run the selected page."""
    configure_page("CampusBite Canteen", "🍽️")
    db.init_db(seed_sample_data=True)
    auth.init_auth_store()
    apply_custom_css()
    os.environ["CAMPUSBITE_APP_RUNNER"] = "1"

    auth_role = st.session_state.get("auth_role")

    if auth_role == "user":
        pages = [
            st.Page(render_home_dashboard, title="Home Dashboard", icon="🏠", default=True),
            st.Page("pages/1_Food_Menu.py", title="Food Menu", icon="🍽️"),
            st.Page("pages/2_Place_Order.py", title="Place an Order", icon="🛒"),
            st.Page("pages/3_My_Orders.py", title="My Orders", icon="🧾"),
        ]
    elif auth_role == "admin":
        pages = [
            st.Page(render_home_dashboard, title="Home Dashboard", icon="🏠", default=True),
            st.Page("pages/1_Food_Menu.py", title="Food Menu", icon="🍽️"),
            st.Page("pages/4_Admin_Orders.py", title="Admin Order Management", icon="🛠️"),
            st.Page("pages/5_Sales_Report.py", title="Daily Sales Report", icon="📊"),
        ]
    else:
        pages = [
            st.Page("pages/0_User_Login.py", title="Student / User Login", icon="🎓", default=True),
            st.Page("pages/6_Admin_Login.py", title="Admin Login", icon="🔐"),
        ]

    pg = st.navigation(pages)
    pg.run()
    # Render sidebar brand after pg.run() so live login & cart status update on the same rerun
    render_sidebar_brand()


if __name__ == "__main__":
    main()
