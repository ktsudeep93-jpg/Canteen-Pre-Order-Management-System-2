"""
pages/0_User_Login.py
---------------------
Separate Student / User Login and Registration page for CampusBite Canteen.
Validates USN and credentials, persists registered students safely,
and unlocks student browsing, ordering, and order tracking features.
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
    configure_page("Student / User Login", "🎓")
    db.init_db(seed_sample_data=True)
    auth.init_auth_store()
    apply_custom_css()

    if os.environ.get("CAMPUSBITE_APP_RUNNER") != "1":
        render_sidebar_brand()

    st.markdown(
        """
        <div class="canteen-hero">
            <h1>🎓 Student / User Login</h1>
            <p>Sign in with your University Seat Number (USN) to browse the menu, pre-order meals, and track orders.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("auth_role") == "user":
        user = st.session_state.get("auth_user", {})
        st.success(f"Already signed in as **{user.get('name')}** (`{user.get('usn')}`).")
        if st.button("🏠 Go to Home Dashboard", type="primary"):
            st.rerun()
        return

    col_main, col_info = st.columns([1.35, 1.0], gap="large")

    with col_main:
        tab_signin, tab_register = st.tabs(["🔑 Student Sign In", "📝 New Student Sign Up"])

        with tab_signin:
            with st.form("student_login_form"):
                usn = st.text_input(
                    "University Seat Number (USN) *",
                    placeholder="e.g., 1RV23CS001",
                    key="student_login_usn",
                )
                password = st.text_input(
                    "Password *",
                    type="password",
                    placeholder="Enter your password",
                    key="student_login_pwd",
                )
                submitted = st.form_submit_button(
                    "🎓 Sign In as Student",
                    type="primary",
                    width="stretch",
                )

                if submitted:
                    ok, msg, user_info = auth.authenticate_student(usn, password)
                    if ok and user_info:
                        st.session_state["auth_role"] = "user"
                        st.session_state["auth_user"] = user_info
                        st.session_state["last_customer_name"] = user_info["name"]
                        st.session_state["last_usn"] = user_info["usn"]
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with tab_register:
            with st.form("student_register_form"):
                reg_name = st.text_input(
                    "Full Name *",
                    placeholder="e.g., Aarav Sharma",
                    key="student_reg_name",
                )
                reg_usn = st.text_input(
                    "University Seat Number (USN) *",
                    placeholder="e.g., 1RV23CS099",
                    key="student_reg_usn",
                )
                reg_pwd = st.text_input(
                    "Create Password (min 6 chars) *",
                    type="password",
                    key="student_reg_pwd",
                )
                reg_confirm = st.text_input(
                    "Confirm Password *",
                    type="password",
                    key="student_reg_confirm",
                )
                reg_submit = st.form_submit_button(
                    "✨ Create Account & Sign In",
                    type="primary",
                    width="stretch",
                )

                if reg_submit:
                    ok, msg, user_info = auth.register_student(
                        name=reg_name,
                        usn=reg_usn,
                        password=reg_pwd,
                        confirm_password=reg_confirm,
                    )
                    if ok and user_info:
                        st.session_state["auth_role"] = "user"
                        st.session_state["auth_user"] = user_info
                        st.session_state["last_customer_name"] = user_info["name"]
                        st.session_state["last_usn"] = user_info["usn"]
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with col_info:
        with st.container(border=True):
            st.subheader("🍽️ Student Portal Guide")
            st.markdown(
                """
                - **New here?** Open **New Student Sign Up** to register with your Name and USN.
                - **Returning student?** Sign in with your USN and password.
                - Browse live menu availability, pre-order meals, and track pickup status in real time.
                """
            )
        st.write("")
        with st.container(border=True):
            st.subheader("🔐 Canteen Staff / Admin?")
            st.caption("Administrators have a dedicated login portal for menu management, order queue updates, and daily sales reports.")
            if st.button("🔐 Switch to Admin Login", width="stretch"):
                try:
                    st.switch_page("pages/6_Admin_Login.py")
                except Exception:
                    st.info("Select **Admin Login** from the left sidebar.")


if __name__ == "__main__" or True:
    main()
