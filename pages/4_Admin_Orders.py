"""
pages/4_Admin_Orders.py
-----------------------
Canteen Administrator Order Management page.
Displays all placed orders, supports filtering by status or searching by
Order ID / Student Name / USN, and updates order status across:
Pending, Preparing, Ready for Pickup, Completed, Cancelled.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

import database as db
from ui_utils import (
    apply_custom_css,
    configure_page,
    format_inr,
    render_sidebar_brand,
    status_badge_html,
)


def main() -> None:
    configure_page("Admin Order Management", "🛠️")
    db.init_db(seed_sample_data=True)
    apply_custom_css()

    if "cart" not in st.session_state:
        st.session_state["cart"] = {}
    if __name__ == "__main__":
        render_sidebar_brand()

    st.markdown(
        """
        <div class="canteen-hero">
            <h1>🛠️ Admin Order Management</h1>
            <p>Monitor incoming student pre-orders, verify food items, and update preparation & pickup statuses.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    all_orders = db.get_all_orders()

    # Status Overview Metrics
    status_counts = {s: 0 for s in db.ORDER_STATUSES}
    for ord_row in all_orders:
        st_name = ord_row["status"]
        if st_name in status_counts:
            status_counts[st_name] += 1

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("⏳ Pending", status_counts["Pending"])
    c2.metric("👨‍🍳 Preparing", status_counts["Preparing"])
    c3.metric("🔔 Ready for Pickup", status_counts["Ready for Pickup"])
    c4.metric("✅ Completed", status_counts["Completed"])
    c5.metric("❌ Cancelled", status_counts["Cancelled"])

    st.divider()

    # Filter & Search Bar
    f1, f2, f3 = st.columns([1.3, 2.0, 0.8])
    with f1:
        status_filter = st.selectbox(
            "Filter by Order Status",
            options=["All"] + db.ORDER_STATUSES,
            key="admin_status_filter",
        )
    with f2:
        search_q = st.text_input(
            "Search by Order ID, Student Name, or USN",
            placeholder="e.g., 101, Aarav, 1RV23CS001...",
            key="admin_order_search",
        )
    with f3:
        st.write("")
        st.write("")
        if st.button("🔄 Refresh", width="stretch"):
            st.rerun()

    filtered_orders = db.get_all_orders(
        status_filter=status_filter,
        search_query=search_q,
    )

    if not filtered_orders:
        st.info("No orders match the selected filter.")
        return

    st.caption(f"Showing **{len(filtered_orders)}** order(s)")

    for order in filtered_orders:
        oid = int(order["order_id"])
        curr_status = order["status"]
        items = db.get_order_items(oid)

        with st.container(border=True):
            top1, top2, top3, top4 = st.columns([1.1, 1.5, 1.2, 1.4])
            top1.markdown(f"### Order `#{oid}`\n{order['total_items']} item(s)")
            top2.markdown(
                f"**{order['customer_name']}**\n\nUSN: `{order['usn']}`"
            )
            top3.markdown(
                f"**Total:** {format_inr(order['total_amount'])}\n\n"
                f"🕒 {order['order_date']}"
            )
            top4.markdown(
                f"**Current Status**\n\n{status_badge_html(curr_status)}",
                unsafe_allow_html=True,
            )

            # Ordered Items Summary
            if items:
                item_summary = ", ".join(
                    f"{it['item_name']} × {it['quantity']}" for it in items
                )
                st.markdown(f"**Items:** {item_summary}")

            with st.expander("📋 View Line Item Details"):
                if items:
                    df = pd.DataFrame(items)[
                        ["item_name", "category", "quantity", "item_price", "subtotal"]
                    ].rename(
                        columns={
                            "item_name": "Food Item",
                            "category": "Category",
                            "quantity": "Qty",
                            "item_price": "Unit Price (₹)",
                            "subtotal": "Subtotal (₹)",
                        }
                    )
                    df["Unit Price (₹)"] = df["Unit Price (₹)"].map(format_inr)
                    df["Subtotal (₹)"] = df["Subtotal (₹)"].map(format_inr)
                    st.dataframe(df, width="stretch", hide_index=True)

            # Update Status Controls
            u1, u2 = st.columns([2, 1])
            with u1:
                new_status = st.selectbox(
                    "Update Status",
                    options=db.ORDER_STATUSES,
                    index=db.ORDER_STATUSES.index(curr_status),
                    key=f"status_select_{oid}",
                    label_visibility="collapsed",
                )
            with u2:
                if st.button(
                    "Update Status",
                    key=f"update_status_btn_{oid}",
                    type="primary",
                    width="stretch",
                ):
                    ok, msg = db.update_order_status(oid, new_status)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)


if __name__ == "__main__" or True:
    main()
