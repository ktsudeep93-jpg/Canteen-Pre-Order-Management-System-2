"""
pages/3_My_Orders.py
--------------------
Student order tracking and order history page.
Students can search by USN or Order ID to view real-time status,
progress indicator, and itemized order details.
"""

from __future__ import annotations

import os
import pandas as pd
import streamlit as st

import database as db
from ui_utils import (
    apply_custom_css,
    build_reorder_cart,
    configure_page,
    format_inr,
    generate_receipt_text,
    render_sidebar_brand,
    require_auth,
    status_badge_html,
)

STATUS_PROGRESS = {
    "Pending": 0.25,
    "Preparing": 0.55,
    "Ready for Pickup": 0.85,
    "Completed": 1.0,
}


def render_order_card(order: dict, key_prefix: str = "ord") -> None:
    """Render an order card with status progress and itemized breakdown."""
    order_id = int(order["order_id"])
    status = order["status"]
    items = db.get_order_items(order_id)

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.1, 1.5, 1.2, 1.2])
        c1.markdown(f"### Order `#{order_id}`")
        c2.markdown(
            f"**{order['customer_name']}**\n\nUSN: `{order['usn']}`"
        )
        c3.markdown(
            f"**Total:** {format_inr(order['total_amount'])}\n\n"
            f"🕒 {order['order_date']}"
        )
        c4.markdown(
            f"**Status**\n\n{status_badge_html(status)}",
            unsafe_allow_html=True,
        )

        # Visual Status Progress
        if status == "Cancelled":
            st.error("This order was cancelled.")
        else:
            st.progress(
                STATUS_PROGRESS.get(status, 0.25),
                text=f"Stage: {status}",
            )

        with st.expander(f"View Ordered Items ({len(items)} line item(s))"):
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

        # Enhancement actions: Download Printable Receipt & Quick Reorder
        act1, act2 = st.columns(2)
        with act1:
            if items:
                receipt_txt = generate_receipt_text(order, items)
                st.download_button(
                    "⬇️ Download Receipt (.txt)",
                    data=receipt_txt,
                    file_name=f"CampusBite_Order_{order_id}.txt",
                    mime="text/plain",
                    key=f"dl_receipt_{key_prefix}_{order_id}",
                    width="stretch",
                )
        with act2:
            if items and st.button(
                "🔁 Reorder These Items",
                key=f"reorder_{key_prefix}_{order_id}",
                width="stretch",
            ):
                live_menu = db.get_all_menu_items()
                new_cart, skipped = build_reorder_cart(items, live_menu)
                if not new_cart:
                    st.warning("None of the items in this order are currently available.")
                else:
                    st.session_state["cart"] = new_cart
                    st.session_state["last_customer_name"] = order["customer_name"]
                    st.session_state["last_usn"] = order["usn"]
                    if skipped:
                        st.session_state["reorder_notice"] = (
                            f"Loaded available items from Order #{order_id} into your cart. "
                            f"Skipped unavailable item(s): {', '.join(skipped)}."
                        )
                    else:
                        st.session_state["reorder_notice"] = (
                            f"Loaded all items from Order #{order_id} into your cart using live prices!"
                        )
                    st.switch_page("pages/2_Place_Order.py")


def main() -> None:
    configure_page("My Orders", "🧾")
    db.init_db(seed_sample_data=True)
    apply_custom_css()

    if "cart" not in st.session_state:
        st.session_state["cart"] = {}
    if os.environ.get("CAMPUSBITE_APP_RUNNER") != "1":
        render_sidebar_brand()

    if not require_auth(("user", "admin")):
        return

    auth_user = st.session_state.get("auth_user") or {}
    if st.session_state.get("auth_role") == "user" and not st.session_state.get("last_usn"):
        st.session_state["last_usn"] = auth_user.get("usn", "")

    st.markdown(
        """
        <div class="canteen-hero">
            <h1>🧾 My Orders & Live Tracking</h1>
            <p>Look up your pre-orders by USN or Order ID to track kitchen preparation and pickup readiness.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_usn, tab_id = st.tabs(["🎓 Search by USN", "🔎 Lookup by Order ID"])

    with tab_usn:
        with st.form("usn_lookup_form"):
            col_in, col_btn = st.columns([3, 1])
            with col_in:
                usn_input = st.text_input(
                    "Enter your USN",
                    value=st.session_state.get("last_usn", ""),
                    placeholder="e.g., 1RV23CS001",
                    key="my_orders_usn",
                )
            with col_btn:
                st.write("")
                st.write("")
                st.form_submit_button("🔍 Find / Refresh", type="primary", width="stretch")

        clean_usn = usn_input.strip().upper()
        if not clean_usn:
            st.info("Enter your University Seat Number (USN) above to view your order history.")
        else:
            st.session_state["last_usn"] = clean_usn
            orders = db.get_orders_by_usn(clean_usn)
            if not orders:
                st.warning(f"No orders found for USN `{clean_usn}`.")
            else:
                st.success(f"Found **{len(orders)}** order(s) for USN `{clean_usn}`.")
                for order in orders:
                    render_order_card(order, key_prefix="usn")

    with tab_id:
        default_oid = st.session_state.get("last_order_id") or 1
        order_id_num = st.number_input(
            "Enter Order ID",
            min_value=1,
            step=1,
            value=int(default_oid),
        )
        order = db.get_order_by_id(int(order_id_num))
        if order:
            render_order_card(order, key_prefix="id")
        else:
            st.warning(f"Order `#{int(order_id_num)}` was not found.")


if __name__ == "__main__" or True:
    main()
