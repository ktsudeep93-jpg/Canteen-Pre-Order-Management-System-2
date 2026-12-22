"""
pages/1_Food_Menu.py
--------------------
Food Menu browsing and Admin Menu Management page.
Supports searching by name, filtering by category/availability,
adding new food items, editing items, toggling availability, and deleting items.
"""

from __future__ import annotations

import os
import streamlit as st

import database as db
from ui_utils import (
    apply_custom_css,
    configure_page,
    format_inr,
    get_category_icon,
    render_food_card,
    render_sidebar_brand,
)


def main() -> None:
    configure_page("Food Menu", "🍽️")
    db.init_db(seed_sample_data=True)
    apply_custom_css()

    # Keep sidebar branding visible when page is launched standalone
    if "cart" not in st.session_state:
        st.session_state["cart"] = {}
    if os.environ.get("CAMPUSBITE_APP_RUNNER") != "1":
        render_sidebar_brand()

    st.markdown(
        """
        <div class="canteen-hero">
            <h1>🍽️ Food Menu & Management</h1>
            <p>Browse delicious campus dishes organized by category, or manage menu items as a canteen administrator.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_browse, tab_manage = st.tabs(["📋 Browse Menu", "⚙️ Manage Menu (Admin)"])

    # ------------------------------------------------------------------
    # TAB 1: BROWSE MENU
    # ------------------------------------------------------------------
    with tab_browse:
        categories = ["All"] + db.get_categories()
        f1, f2, f3 = st.columns([2, 1.2, 1.2])
        with f1:
            search_query = st.text_input(
                "🔍 Search food items by name",
                placeholder="e.g., Masala Dosa, Samosa, Chai...",
                key="menu_search",
            )
        with f2:
            selected_category = st.selectbox(
                "📂 Filter by Category",
                options=categories,
                key="menu_category_filter",
            )
        with f3:
            avail_filter = st.selectbox(
                "✅ Availability",
                options=["All Items", "Available Only", "Unavailable Only"],
                key="menu_avail_filter",
            )

        items = db.get_all_menu_items(
            category=selected_category,
            search_query=search_query,
            only_available=(avail_filter == "Available Only"),
        )
        if avail_filter == "Unavailable Only":
            items = [item for item in items if int(item["availability"]) == 0]

        if not items:
            st.warning("No food items match your current search or filter.")
        else:
            popular_ids = {
                int(row["item_id"]) for row in db.get_top_selling_items(limit=3)
            }
            st.caption(f"Showing **{len(items)}** menu item(s)")
            # Group items cleanly by category
            grouped: dict[str, list[dict]] = {}
            for item in items:
                grouped.setdefault(item["category"], []).append(item)

            for cat, cat_items in grouped.items():
                icon = get_category_icon(cat)
                st.subheader(f"{icon} {cat} ({len(cat_items)})")
                cols = st.columns(3)
                for idx, item in enumerate(cat_items):
                    with cols[idx % 3]:
                        render_food_card(
                            item,
                            is_popular=(int(item["item_id"]) in popular_ids),
                        )
                        is_avail = int(item["availability"]) == 1
                        if is_avail:
                            if st.button(
                                "➕ Add to Cart",
                                key=f"menu_add_{item['item_id']}",
                                width="stretch",
                            ):
                                cart = st.session_state.setdefault("cart", {})
                                iid = int(item["item_id"])
                                if iid in cart:
                                    cart[iid]["quantity"] += 1
                                else:
                                    cart[iid] = {
                                        "item_id": iid,
                                        "item_name": item["item_name"],
                                        "category": item["category"],
                                        "price": float(item["price"]),
                                        "quantity": 1,
                                    }
                                st.success(f"Added {item['item_name']} to cart!")
                        else:
                            st.button(
                                "🚫 Unavailable",
                                key=f"menu_unavail_{item['item_id']}",
                                disabled=True,
                                width="stretch",
                            )

    # ------------------------------------------------------------------
    # TAB 2: MANAGE MENU (ADMIN)
    # ------------------------------------------------------------------
    with tab_manage:
        col_add, col_edit = st.columns(2)

        # Add New Food Item
        with col_add:
            st.subheader("➕ Add New Food Item")
            existing_cats = db.get_categories()
            cat_options = existing_cats + ["Other (Custom Category)"]

            with st.form("add_menu_item_form", clear_on_submit=True):
                new_name = st.text_input(
                    "Food Item Name *",
                    placeholder="e.g., Cheese Sandwich",
                )
                chosen_cat = st.selectbox("Category *", options=cat_options)
                custom_cat = st.text_input(
                    "Custom Category Name (if 'Other' selected)",
                    placeholder="e.g., South Indian Specials",
                )
                new_price = st.number_input(
                    "Price (₹) *",
                    min_value=1.0,
                    max_value=10000.0,
                    value=40.0,
                    step=5.0,
                    format="%.2f",
                )
                new_avail = st.checkbox("Available for Ordering", value=True)
                submitted = st.form_submit_button(
                    "Add Food Item", type="primary", width="stretch"
                )

                if submitted:
                    final_cat = (
                        custom_cat.strip()
                        if chosen_cat == "Other (Custom Category)"
                        else chosen_cat
                    )
                    ok, msg, _ = db.add_menu_item(
                        item_name=new_name,
                        category=final_cat,
                        price=new_price,
                        availability=1 if new_avail else 0,
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        # Edit, Toggle Availability, or Delete Existing Item
        with col_edit:
            st.subheader("✏️ Edit / Delete Menu Item")
            all_items = db.get_all_menu_items()

            if not all_items:
                st.info("No menu items available to edit yet.")
            else:
                item_map = {
                    f"#{it['item_id']} — {it['item_name']} ({it['category']}) | {format_inr(it['price'])} [{'Available' if it['availability'] == 1 else 'Unavailable'}]": it
                    for it in all_items
                }
                selected_label = st.selectbox(
                    "Select Item to Manage",
                    options=list(item_map.keys()),
                    key="admin_edit_select",
                )
                target_item = item_map[selected_label]
                target_id = int(target_item["item_id"])

                # Quick Availability Toggle
                curr_avail = int(target_item["availability"]) == 1
                toggle_label = (
                    "🔴 Mark as Unavailable" if curr_avail else "🟢 Mark as Available"
                )
                if st.button(toggle_label, width="stretch"):
                    ok, msg = db.toggle_item_availability(
                        target_id, 0 if curr_avail else 1
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

                with st.form(f"edit_menu_item_form_{target_id}"):
                    edit_name = st.text_input(
                        "Item Name *", value=target_item["item_name"]
                    )
                    edit_cats = db.get_categories()
                    if target_item["category"] not in edit_cats:
                        edit_cats.append(target_item["category"])
                    edit_cat = st.selectbox(
                        "Category *",
                        options=edit_cats,
                        index=edit_cats.index(target_item["category"]),
                    )
                    edit_price = st.number_input(
                        "Price (₹) *",
                        min_value=1.0,
                        max_value=10000.0,
                        value=float(target_item["price"]),
                        step=5.0,
                        format="%.2f",
                    )
                    edit_avail = st.checkbox(
                        "Available for Ordering",
                        value=bool(int(target_item["availability"]) == 1),
                    )
                    save_btn = st.form_submit_button(
                        "💾 Save Changes", type="primary", width="stretch"
                    )
                    if save_btn:
                        ok, msg = db.update_menu_item(
                            item_id=target_id,
                            item_name=edit_name,
                            category=edit_cat,
                            price=edit_price,
                            availability=1 if edit_avail else 0,
                        )
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

                with st.expander("🗑️ Delete Menu Item"):
                    st.warning(
                        "Deleting removes this item permanently. Items linked to past orders "
                        "cannot be deleted to protect sales records — mark them Unavailable instead."
                    )
                    confirm_del = st.checkbox(
                        f"Confirm permanent deletion of '{target_item['item_name']}'",
                        key=f"confirm_del_{target_id}",
                    )
                    if st.button(
                        "Delete Item",
                        key=f"del_btn_{target_id}",
                        disabled=not confirm_del,
                        width="stretch",
                    ):
                        ok, msg = db.delete_menu_item(target_id)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)


if __name__ == "__main__" or True:
    main()
