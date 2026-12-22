"""
ui_utils.py
-----------
Shared Streamlit UI helpers, CSS styling, currency formatting,
status badges, and sidebar branding for CampusBite Canteen.
"""

from __future__ import annotations

import html
from pathlib import Path
import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
LOGO_PATH = ASSETS_DIR / "logo.png"

CATEGORY_ICONS: dict[str, str] = {
    "Breakfast": "🍳",
    "Snacks": "🥟",
    "Main Course": "🍛",
    "Beverages": "☕",
    "Desserts": "🍮",
}

STATUS_STYLES: dict[str, tuple[str, str, str]] = {
    # status: (bg_color, text_color, emoji)
    "Pending": ("#FEF3C7", "#92400E", "⏳"),
    "Preparing": ("#DBEAFE", "#1E40AF", "👨‍🍳"),
    "Ready for Pickup": ("#D1FAE5", "#065F46", "🔔"),
    "Completed": ("#DCFCE7", "#166534", "✅"),
    "Cancelled": ("#FEE2E2", "#991B1B", "❌"),
}


def format_inr(amount: float | int) -> str:
    """Format a numeric value as Indian Rupees (₹)."""
    try:
        val = float(amount)
    except (TypeError, ValueError):
        val = 0.0
    return f"₹{val:,.2f}"


def get_category_icon(category: str) -> str:
    """Return an emoji icon for a food category."""
    return CATEGORY_ICONS.get(category, "🍽️")


def status_badge_html(status: str) -> str:
    """Return a clean HTML badge pill for an order status."""
    bg, fg, icon = STATUS_STYLES.get(status, ("#F1F5F9", "#334155", "📌"))
    safe_status = html.escape(status)
    return (
        f'<span style="display:inline-block;padding:0.22rem 0.65rem;'
        f'border-radius:999px;background:{bg};color:{fg};'
        f'font-weight:600;font-size:0.82rem;">{icon} {safe_status}</span>'
    )


def availability_badge_html(is_available: int | bool) -> str:
    """Return a clean HTML pill indicating item availability."""
    if int(is_available) == 1:
        return (
            '<span style="display:inline-block;padding:0.18rem 0.55rem;'
            'border-radius:999px;background:#DCFCE7;color:#166534;'
            'font-weight:600;font-size:0.78rem;">● Available</span>'
        )
    return (
        '<span style="display:inline-block;padding:0.18rem 0.55rem;'
        'border-radius:999px;background:#FEE2E2;color:#991B1B;'
        'font-weight:600;font-size:0.78rem;">● Unavailable</span>'
    )


def configure_page(page_title: str, page_icon: str = "🍽️") -> None:
    """
    Safely configure Streamlit page metadata.
    When navigated through app.py's st.navigation(), set_page_config is already
    called by app.py, so duplicate calls are safely ignored.
    """
    try:
        st.set_page_config(
            page_title=f"{page_title} | CampusBite Canteen",
            page_icon=page_icon,
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except st.errors.StreamlitAPIException:
        pass


def apply_custom_css() -> None:
    """Inject modern canteen-themed CSS styles into the Streamlit app."""
    st.markdown(
        """
        <style>
        /* Hero banner styling */
        .canteen-hero {
            background: linear-gradient(135deg, #E85D04 0%, #F48C06 60%, #FAA307 100%);
            padding: 1.5rem 2rem;
            border-radius: 16px;
            color: #FFFFFF;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 20px rgba(232, 93, 4, 0.18);
        }
        .canteen-hero h1 {
            margin: 0 0 0.35rem 0;
            font-size: 2rem;
            font-weight: 800;
            color: #FFFFFF !important;
        }
        .canteen-hero p {
            margin: 0;
            font-size: 1rem;
            opacity: 0.96;
            color: #FFFDF9 !important;
        }
        .canteen-hero-admin {
            background: linear-gradient(135deg, #0F172A 0%, #1E3A5F 60%, #0F766E 100%);
            padding: 1.5rem 2rem;
            border-radius: 16px;
            color: #FFFFFF;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 20px rgba(15, 23, 42, 0.22);
        }
        .canteen-hero-admin h1 {
            margin: 0 0 0.35rem 0;
            font-size: 2rem;
            font-weight: 800;
            color: #FFFFFF !important;
        }
        .canteen-hero-admin p {
            margin: 0;
            font-size: 1rem;
            opacity: 0.95;
            color: #E2E8F0 !important;
        }

        /* Food menu cards */
        .food-card {
            background: #FFFFFF;
            border: 1px solid #FDE2C8;
            border-left: 5px solid #E85D04;
            border-radius: 12px;
            padding: 1rem 1.1rem;
            margin-bottom: 0.65rem;
            box-shadow: 0 2px 8px rgba(30, 41, 59, 0.05);
        }
        .food-card-unavailable {
            background: #FAFAFA;
            border: 1px solid #E2E8F0;
            border-left: 5px solid #94A3B8;
            border-radius: 12px;
            padding: 1rem 1.1rem;
            margin-bottom: 0.65rem;
            opacity: 0.85;
        }
        .food-card-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #1E293B;
            margin-bottom: 0.25rem;
        }
        .food-card-price {
            font-size: 1.15rem;
            font-weight: 800;
            color: #E85D04;
            margin-top: 0.35rem;
        }
        .category-pill {
            display: inline-block;
            background: #FFF4E6;
            color: #9A3412;
            padding: 0.15rem 0.55rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            margin-right: 0.4rem;
        }
        .popular-pill {
            display: inline-block;
            background: #FEF9C3;
            color: #854D0E;
            padding: 0.15rem 0.55rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            margin-left: 0.3rem;
        }

        /* Metric card borders */
        div[data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #FDE2C8;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            box-shadow: 0 2px 6px rgba(30, 41, 59, 0.04);
        }

        /* Cart summary box */
        .summary-box {
            background: #FFF4E6;
            border: 1px solid #FDBA74;
            border-radius: 12px;
            padding: 1rem 1.2rem;
            margin: 0.75rem 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def logout_user() -> None:
    """Clear current user authentication state and transient cart/order context."""
    for key in [
        "auth_role",
        "auth_user",
        "cart",
        "last_order_id",
        "last_customer_name",
        "last_usn",
        "reorder_notice",
    ]:
        st.session_state.pop(key, None)


def require_auth(allowed_roles: tuple[str, ...] = ("user", "admin")) -> bool:
    """
    Guard a Streamlit page by role ('user' and/or 'admin').
    Displays a friendly login prompt or access denial and returns False if unauthorized.
    """
    role = st.session_state.get("auth_role")
    if role is None:
        st.warning("🔒 Please sign in as a Student or Administrator to access this page.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🎓 Go to Student / User Login", type="primary", width="stretch"):
                try:
                    st.switch_page("pages/0_User_Login.py")
                except Exception:
                    pass
        with c2:
            if st.button("🔐 Go to Admin Login", width="stretch"):
                try:
                    st.switch_page("pages/6_Admin_Login.py")
                except Exception:
                    pass
        return False

    if role not in allowed_roles:
        st.error("⛔ Access denied. This page requires Canteen Administrator privileges.")
        if st.button("🔐 Sign In as Admin", type="primary"):
            logout_user()
            try:
                st.switch_page("pages/6_Admin_Login.py")
            except Exception:
                st.rerun()
        return False

    return True


def render_sidebar_brand() -> None:
    """Display canteen logo, user session badge, cart badge, and logout button in sidebar."""
    with st.sidebar:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=140)
        st.markdown("### 🍽️ CampusBite Canteen")
        st.caption("Skip the queue. Pre-order fresh campus meals!")

        auth_role = st.session_state.get("auth_role")
        auth_user = st.session_state.get("auth_user") or {}

        if auth_role == "user":
            st.success(
                f"🎓 **{auth_user.get('name', 'Student')}**\n\n"
                f"USN: `{auth_user.get('usn', '')}`"
            )
        elif auth_role == "admin":
            st.info(
                f"🛡️ **Canteen Admin**\n\n"
                f"Account: `{auth_user.get('username', 'admin')}`"
            )
        else:
            st.caption("🔒 Not signed in — select a portal above.")

        cart = st.session_state.get("cart", {})
        if cart and auth_role == "user":
            total_qty = sum(item["quantity"] for item in cart.values())
            total_val = sum(item["quantity"] * item["price"] for item in cart.values())
            st.info(f"🛒 Cart: **{total_qty} item(s)** — **{format_inr(total_val)}**")

        if auth_role in ("user", "admin"):
            if st.button("🚪 Logout", key="sidebar_logout_btn", width="stretch"):
                logout_user()
                st.rerun()

        st.divider()
        st.caption("🕒 Open: Mon–Sat | 8:00 AM – 6:00 PM")
        st.caption("💰 All prices in Indian Rupees (₹)")


def render_food_card(item: dict, is_popular: bool = False) -> None:
    """Render an attractive HTML food item card without Markdown code-block indentation."""
    is_avail = int(item.get("availability", 0)) == 1
    card_cls = "food-card" if is_avail else "food-card-unavailable"
    icon = get_category_icon(item["category"])
    safe_name = html.escape(str(item["item_name"]))
    safe_cat = html.escape(str(item["category"]))
    popular_html = '<span class="popular-pill">🔥 Popular</span>' if is_popular else ""
    avail_html = availability_badge_html(is_avail)
    price_str = format_inr(item["price"])

    card_html = (
        f'<div class="{card_cls}">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.35rem;">'
        f'<div><span class="category-pill">{icon} {safe_cat}</span>{popular_html}</div>'
        f'<div>{avail_html}</div>'
        f'</div>'
        f'<div class="food-card-title" style="margin-top:0.45rem;">{safe_name}</div>'
        f'<div class="food-card-price">{price_str}</div>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def generate_receipt_text(order: dict, items: list[dict]) -> str:
    """Build a printable plain-text order token and itemized receipt."""
    lines = [
        "==========================================",
        "       CAMPUSBITE CANTEEN PRE-ORDER       ",
        "==========================================",
        f"Order Token   : #{order['order_id']}",
        f"Student Name  : {order['customer_name']}",
        f"USN           : {order['usn']}",
        f"Order Date    : {order['order_date']}",
        f"Status        : {order['status']}",
        "------------------------------------------",
        "ITEMS:",
    ]
    for idx, it in enumerate(items, start=1):
        lines.append(
            f"{idx}. {it['item_name']} x{it['quantity']} @ "
            f"Rs.{it['item_price']:.2f} = Rs.{it['subtotal']:.2f}"
        )
    lines.extend(
        [
            "------------------------------------------",
            f"TOTAL AMOUNT  : Rs.{float(order['total_amount']):.2f}",
            "==========================================",
            "Show your Order Token at the pickup counter.",
        ]
    )
    return "\n".join(lines)


def build_reorder_cart(
    past_items: list[dict], live_items: list[dict]
) -> tuple[dict[int, dict], list[str]]:
    """
    Build a cart dictionary from past order items using live menu availability and prices.
    Returns (new_cart, skipped_item_names).
    """
    live_by_id = {int(it["item_id"]): it for it in live_items}
    new_cart: dict[int, dict] = {}
    skipped: list[str] = []

    for past in past_items:
        iid = int(past["item_id"])
        live = live_by_id.get(iid)
        if not live or int(live["availability"]) != 1:
            skipped.append(str(past["item_name"]))
            continue
        new_cart[iid] = {
            "item_id": iid,
            "item_name": live["item_name"],
            "category": live["category"],
            "price": float(live["price"]),
            "quantity": min(50, max(1, int(past["quantity"]))),
        }
    return new_cart, skipped

