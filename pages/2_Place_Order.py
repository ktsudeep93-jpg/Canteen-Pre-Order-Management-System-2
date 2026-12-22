"""
pages/2_Place_Order.py
----------------------
Student food ordering page with search, category filter,
quantity selection, interactive shopping cart, live subtotal & total calculation,
customer/USN validation, and atomic multi-item order placement.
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
    generate_receipt_text,
    get_category_icon,
    render_food_card,
    render_sidebar_brand,
    require_auth,
    status_badge_html,
)


def init_cart_state() -> None:
    """Ensure shopping cart and confirmation state exist in session_state."""
    if "cart" not in st.session_state:
        st.session_state["cart"] = {}
    if "last_order_id" not in st.session_state:
        st.session_state["last_order_id"] = None


def add_to_cart(item: dict, quantity: int) -> None:
    """Add or update an item inside the shopping cart with strict validation."""
    if int(item.get("availability", 0)) != 1:
        st.error(f"'{item['item_name']}' is currently unavailable and cannot be ordered.")
        return
    if int(quantity) <= 0:
        st.error("Quantity must be greater than zero.")
        return

    cart = st.session_state["cart"]
    item_id = int(item["item_id"])
    if item_id in cart:
        new_qty = min(50, cart[item_id]["quantity"] + int(quantity))
        cart[item_id]["quantity"] = new_qty
        cart[item_id]["price"] = float(item["price"])
    else:
        cart[item_id] = {
            "item_id": item_id,
            "item_name": item["item_name"],
            "category": item["category"],
            "price": float(item["price"]),
            "quantity": min(50, int(quantity)),
        }


def render_order_confirmation(order_id: int) -> None:
    """Display confirmation card and full itemized summary for a newly placed order."""
    order = db.get_order_by_id(order_id)
    order_items = db.get_order_items(order_id)
    if not order:
        return

    st.success(f"🎉 Order **#{order['order_id']}** confirmed! Your food pre-order has been sent to the canteen.")
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        c1.markdown(f"**Order ID:** `#{order['order_id']}`")
        c2.markdown(f"**Student:** {order['customer_name']} (`{order['usn']}`)")
        c3.markdown(f"**Status:** {status_badge_html(order['status'])}", unsafe_allow_html=True)

        if order_items:
            df = pd.DataFrame(order_items)[["item_name", "quantity", "item_price", "subtotal"]].rename(
                columns={
                    "item_name": "Food Item",
                    "quantity": "Qty",
                    "item_price": "Unit Price (₹)",
                    "subtotal": "Subtotal (₹)",
                }
            )
            df["Unit Price (₹)"] = df["Unit Price (₹)"].map(format_inr)
            df["Subtotal (₹)"] = df["Subtotal (₹)"].map(format_inr)
            st.dataframe(df, width="stretch", hide_index=True)

        st.markdown(f"### Total Paid / Payable: **{format_inr(order['total_amount'])}**")

        receipt_text = generate_receipt_text(order, order_items)
        col_btn1, col_btn2, col_btn3 = st.columns(3)
        with col_btn1:
            st.download_button(
                "⬇️ Download Token Receipt",
                data=receipt_text,
                file_name=f"CampusBite_Order_{order['order_id']}.txt",
                mime="text/plain",
                width="stretch",
            )
        with col_btn2:
            if st.button("🧾 Track in My Orders", width="stretch"):
                st.switch_page("pages/3_My_Orders.py")
        with col_btn3:
            if st.button("🔄 Dismiss Confirmation", width="stretch"):
                st.session_state["last_order_id"] = None
                st.rerun()


def main() -> None:
    configure_page("Place an Order", "🛒")
    db.init_db(seed_sample_data=True)
    apply_custom_css()
    init_cart_state()

    if os.environ.get("CAMPUSBITE_APP_RUNNER") != "1":
        render_sidebar_brand()

    if not require_auth(("user", "admin")):
        return

    # Auto-populate logged-in student profile when not yet set
    auth_user = st.session_state.get("auth_user") or {}
    if st.session_state.get("auth_role") == "user":
        st.session_state.setdefault("last_customer_name", auth_user.get("name", ""))
        st.session_state.setdefault("last_usn", auth_user.get("usn", ""))

    st.markdown(
        """
        <div class="canteen-hero">
            <h1>🛒 Place a Pre-Order</h1>
            <p>Select multiple items, adjust quantities, review your live order summary, and receive an instant Order ID.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Show confirmation banner if an order was just placed
    if st.session_state.get("last_order_id"):
        render_order_confirmation(int(st.session_state["last_order_id"]))
        st.divider()

    # Live Queue Wait Estimate & Reorder Notice
    if st.session_state.get("reorder_notice"):
        st.info(st.session_state.pop("reorder_notice"))

    queue_info = db.get_queue_estimate()
    st.info(
        f"⏱️ **Estimated Pickup Wait:** ~{queue_info['estimated_wait_mins']} mins "
        f"({queue_info['active_queue']} active order(s) in kitchen queue, "
        f"{queue_info['ready']} ready for pickup)"
    )

    menu_col, cart_col = st.columns([1.45, 1.0], gap="large")

    # ------------------------------------------------------------------
    # LEFT COLUMN: AVAILABLE FOOD ITEMS & SELECTION
    # ------------------------------------------------------------------
    with menu_col:
        st.subheader("🍲 Select Food Items")
        categories = ["All"] + db.get_categories()

        s1, s2, s3 = st.columns([1.8, 1.2, 1.0])
        with s1:
            search_q = st.text_input(
                "🔍 Search Menu",
                placeholder="Search item name...",
                key="order_search",
            )
        with s2:
            cat_filter = st.selectbox(
                "📂 Category",
                options=categories,
                key="order_cat",
            )
        with s3:
            show_unavail = st.checkbox(
                "Show Unavailable",
                value=True,
                help="Unavailable items are displayed as disabled and cannot be ordered.",
            )

        items = db.get_all_menu_items(
            category=cat_filter,
            search_query=search_q,
            only_available=not show_unavail,
        )

        if not items:
            st.info("No menu items match your search criteria.")
        else:
            popular_ids = {
                int(row["item_id"]) for row in db.get_top_selling_items(limit=3)
            }
            grouped: dict[str, list[dict]] = {}
            for it in items:
                grouped.setdefault(it["category"], []).append(it)

            for cat, cat_items in grouped.items():
                st.markdown(f"#### {get_category_icon(cat)} {cat}")
                cols = st.columns(2)
                for idx, item in enumerate(cat_items):
                    with cols[idx % 2]:
                        render_food_card(
                            item,
                            is_popular=(int(item["item_id"]) in popular_ids),
                        )
                        is_avail = int(item["availability"]) == 1
                        qty_col, btn_col = st.columns([1, 1.4])
                        with qty_col:
                            qty = st.number_input(
                                "Qty",
                                min_value=1,
                                max_value=50,
                                value=1,
                                step=1,
                                key=f"qty_input_{item['item_id']}",
                                label_visibility="collapsed",
                                disabled=not is_avail,
                            )
                        with btn_col:
                            if is_avail:
                                if st.button(
                                    "➕ Add to Cart",
                                    key=f"add_btn_{item['item_id']}",
                                    width="stretch",
                                ):
                                    add_to_cart(item, int(qty))
                                    st.rerun()
                            else:
                                st.button(
                                    "🚫 Unavailable",
                                    key=f"disabled_btn_{item['item_id']}",
                                    disabled=True,
                                    width="stretch",
                                )

    # ------------------------------------------------------------------
    # RIGHT COLUMN: SHOPPING CART, SUMMARY & CHECKOUT FORM
    # ------------------------------------------------------------------
    with cart_col:
        st.subheader("🛍️ Your Cart & Order Summary")
        cart: dict[int, dict] = st.session_state["cart"]

        if not cart:
            st.info("Your cart is empty. Pick items from the menu to start your pre-order!")
        else:
            grand_total = 0.0
            total_units = 0

            for item_id in list(cart.keys()):
                entry = cart[item_id]
                subtotal = round(entry["price"] * entry["quantity"], 2)
                grand_total += subtotal
                total_units += entry["quantity"]

                with st.container(border=True):
                    st.markdown(f"**{entry['item_name']}**")
                    st.caption(
                        f"{format_inr(entry['price'])} × {entry['quantity']} = **{format_inr(subtotal)}**"
                    )
                    b1, b2, b3 = st.columns(3)
                    with b1:
                        if st.button("➖", key=f"dec_{item_id}", help="Decrease quantity", width="stretch"):
                            if entry["quantity"] > 1:
                                entry["quantity"] -= 1
                            else:
                                del cart[item_id]
                            st.rerun()
                    with b2:
                        if st.button("➕", key=f"inc_{item_id}", help="Increase quantity", width="stretch"):
                            if entry["quantity"] < 50:
                                entry["quantity"] += 1
                            st.rerun()
                    with b3:
                        if st.button("🗑️", key=f"rem_{item_id}", help="Remove item", width="stretch"):
                            del cart[item_id]
                            st.rerun()

            if st.button("🧹 Clear Cart", width="stretch"):
                st.session_state["cart"] = {}
                st.rerun()

            # Complete Order Summary before Confirmation
            summary_html = (
                f'<div class="summary-box">'
                f'<strong>📋 Order Summary</strong><br/>'
                f'Distinct Items: <b>{len(cart)}</b> &nbsp;|&nbsp; Total Units: <b>{total_units}</b><br/>'
                f'<span style="font-size:1.25rem;font-weight:800;color:#E85D04;">'
                f'Grand Total: {format_inr(grand_total)}'
                f'</span></div>'
            )
            st.markdown(summary_html, unsafe_allow_html=True)

            # Student Details & Confirmation Form
            st.markdown("#### 🎓 Student Details")
            with st.form("checkout_form"):
                customer_name = st.text_input(
                    "Full Name *",
                    value=st.session_state.get("last_customer_name", ""),
                    placeholder="e.g., Aarav Sharma",
                )
                usn = st.text_input(
                    "USN (University Seat Number) *",
                    value=st.session_state.get("last_usn", ""),
                    placeholder="e.g., 1RV23CS001",
                )
                confirm_order = st.form_submit_button(
                    "✅ Confirm & Place Order",
                    type="primary",
                    width="stretch",
                )

                if confirm_order:
                    cart_payload = [
                        {"item_id": item_id, "quantity": entry["quantity"]}
                        for item_id, entry in cart.items()
                    ]
                    ok, msg, order_id = db.place_order(
                        customer_name=customer_name,
                        usn=usn,
                        cart_items=cart_payload,
                    )
                    if ok and order_id is not None:
                        st.session_state["last_customer_name"] = customer_name.strip()
                        st.session_state["last_usn"] = usn.strip().upper()
                        st.session_state["last_order_id"] = order_id
                        st.session_state["cart"] = {}
                        st.rerun()
                    else:
                        st.error(msg)


if __name__ == "__main__" or True:
    main()
