"""
pages/6_Admin_Login.py
----------------------
Separate Canteen Administrator Login page for CampusBite Canteen.
Unlocks Menu CRUD Management, Order Status Management, and Daily Sales Reports.
"""

from __future__ import annotations

import os
import streamlit as st

import auth
import database as db
from ui_utils import (
    apply_custom_css,
    configure_page,
    render_sidebar_brand,
)


def main() -> None:
    configure_page("Admin Login", "🔐")
    db.init_db(seed_sample_data=True)
    auth.init_auth_store()
    apply_custom_css()

    if os.environ.get("CAMPUSBITE_APP_RUNNER") != "1":
        render_sidebar_brand()

    st.markdown(
        """
        <div class="canteen-hero-admin">
            <h1>🔐 Canteen Administrator Login</h1>
            <p>Authorized staff portal for managing food menus, processing student pre-orders, and viewing daily sales reports.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("auth_role") == "admin":
        st.success("Already signed in as **Canteen Administrator**.")
        if st.button("🏠 Go to Admin Dashboard", type="primary"):
            st.rerun()
        return

    col_form, col_info = st.columns([1.3, 1.0], gap="large")

    with col_form:
        with st.container(border=True):
            st.subheader("🛡️ Staff Credentials")
            with st.form("admin_login_form"):
                username = st.text_input(
                    "Admin Username *",
                    placeholder="e.g., admin",
                    key="admin_login_user",
                )
                password = st.text_input(
                    "Admin Password *",
                    type="password",
                    placeholder="Enter administrator password",
                    key="admin_login_pwd",
                )
                submitted = st.form_submit_button(
                    "🔐 Sign In as Administrator",
                    type="primary",
                    width="stretch",
                )

                if submitted:
                    ok, msg, admin_info = auth.authenticate_admin(username, password)
                    if ok and admin_info:
                        st.session_state["auth_role"] = "admin"
                        st.session_state["auth_user"] = admin_info
                        st.session_state.pop("cart", None)
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with col_info:
        with st.container(border=True):
            st.subheader("🛡️ Administrator Portal")
            st.markdown(
                """
                Sign in with your canteen staff credentials to:
                - Add, edit, or toggle availability of menu items.
                - Track incoming orders and update preparation statuses.
                - Review daily sales analytics and export reports.
                """
            )
        st.write("")
        with st.container(border=True):
            st.subheader("🎓 Are you a Student?")
            st.caption("Students should sign in through the Student Portal to browse food and place pre-orders.")
            if st.button("🎓 Switch to Student / User Login", width="stretch"):
                try:
                    st.switch_page("pages/0_User_Login.py")
                except Exception:
                    st.info("Select **Student / User Login** from the left sidebar.")


if __name__ == "__main__" or True:
    main()
