"""
tests/test_canteen.py
---------------------
Comprehensive automated test suite for CampusBite Canteen Pre-Order Management System.
Covers all 10 mandatory testing requirements from the project specification plus
Streamlit AppTest smoke verification for all pages.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import database as db


class TestCanteenDatabaseAndBusinessLogic(unittest.TestCase):
    """Tests covering schema, CRUD, order calculation, status workflow, and validation."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.test_db = Path(self.tmp_dir.name) / "test_canteen.db"
        db.init_db(seed_sample_data=True, db_path=self.test_db)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_01_database_schema_and_foreign_keys(self) -> None:
        """Verify all three required tables and foreign key enforcement exist."""
        with db.get_connection(self.test_db) as conn:
            tables = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
                ).fetchall()
            }
            self.assertEqual(tables, {"menu_items", "orders", "order_items"})
            fk_enabled = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
            self.assertEqual(fk_enabled, 1)

    def test_02_add_and_display_food_menu(self) -> None:
        """Test 1 & 2: Add a new food item and display/search/filter the food menu."""
        ok, msg, new_id = db.add_menu_item(
            item_name="Butter Pav Bhaji",
            category="Snacks",
            price=65.0,
            availability=1,
            db_path=self.test_db,
        )
        self.assertTrue(ok, msg)
        self.assertIsNotNone(new_id)

        all_items = db.get_all_menu_items(db_path=self.test_db)
        names = [it["item_name"] for it in all_items]
        self.assertIn("Butter Pav Bhaji", names)

        # Search by name and filter by category
        filtered = db.get_all_menu_items(
            category="Snacks",
            search_query="Pav Bhaji",
            db_path=self.test_db,
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["price"], 65.0)

        # Duplicate item name rejection
        dup_ok, _, _ = db.add_menu_item("butter pav bhaji", "Snacks", 65.0, 1, db_path=self.test_db)
        self.assertFalse(dup_ok)

    def test_03_place_order_single_item(self) -> None:
        """Test 3: Place an order with one item and verify DB records."""
        items = db.get_all_menu_items(only_available=True, db_path=self.test_db)
        first_item = items[0]

        ok, msg, order_id = db.place_order(
            customer_name="Aarav Sharma",
            usn="1RV23CS001",
            cart_items=[{"item_id": first_item["item_id"], "quantity": 2}],
            db_path=self.test_db,
        )
        self.assertTrue(ok, msg)
        self.assertIsNotNone(order_id)

        order = db.get_order_by_id(order_id, db_path=self.test_db)
        self.assertIsNotNone(order)
        self.assertEqual(order["customer_name"], "Aarav Sharma")
        self.assertEqual(order["usn"], "1RV23CS001")
        self.assertEqual(order["status"], "Pending")
        self.assertAlmostEqual(order["total_amount"], round(first_item["price"] * 2, 2))

        order_lines = db.get_order_items(order_id, db_path=self.test_db)
        self.assertEqual(len(order_lines), 1)
        self.assertEqual(order_lines[0]["quantity"], 2)

    def test_04_place_order_multiple_items_and_total_calculation(self) -> None:
        """Test 4 & 5: Place an order with multiple items and verify total amount calculation."""
        items = db.get_all_menu_items(only_available=True, db_path=self.test_db)
        item_a, item_b, item_c = items[0], items[1], items[2]

        expected_total = round(
            item_a["price"] * 2 + item_b["price"] * 3 + item_c["price"] * 1, 2
        )

        ok, msg, order_id = db.place_order(
            customer_name="Diya Nair",
            usn="4MW22AI019",
            cart_items=[
                {"item_id": item_a["item_id"], "quantity": 2},
                {"item_id": item_b["item_id"], "quantity": 3},
                {"item_id": item_c["item_id"], "quantity": 1},
            ],
            db_path=self.test_db,
        )
        self.assertTrue(ok, msg)
        order = db.get_order_by_id(order_id, db_path=self.test_db)
        self.assertAlmostEqual(order["total_amount"], expected_total)

        lines = db.get_order_items(order_id, db_path=self.test_db)
        self.assertEqual(len(lines), 3)
        computed_from_lines = round(sum(line["subtotal"] for line in lines), 2)
        self.assertAlmostEqual(computed_from_lines, expected_total)

    def test_05_update_order_status_and_daily_reports(self) -> None:
        """Test 6, 7 & 8: Update order status, check daily orders, and verify daily sales."""
        items = db.get_all_menu_items(only_available=True, db_path=self.test_db)
        it1, it2 = items[0], items[1]

        _, _, oid1 = db.place_order(
            "Rohan Verma", "1MS23IS010",
            [{"item_id": it1["item_id"], "quantity": 2}],
            db_path=self.test_db,
        )
        _, _, oid2 = db.place_order(
            "Sneha Rao", "1MS23IS011",
            [{"item_id": it2["item_id"], "quantity": 1}],
            db_path=self.test_db,
        )
        _, _, oid3 = db.place_order(
            "Kabir Mehta", "1MS23IS012",
            [{"item_id": it1["item_id"], "quantity": 3}],
            db_path=self.test_db,
        )

        # Progress through valid statuses
        for st_val in ["Preparing", "Ready for Pickup", "Completed"]:
            ok, msg = db.update_order_status(oid1, st_val, db_path=self.test_db)
            self.assertTrue(ok, msg)

        # Cancel oid3 (Cancelled revenue should be excluded from daily sales)
        ok_cancel, _ = db.update_order_status(oid3, "Cancelled", db_path=self.test_db)
        self.assertTrue(ok_cancel)

        # Invalid status rejection
        ok_bad, _ = db.update_order_status(oid2, "Shipped", db_path=self.test_db)
        self.assertFalse(ok_bad)

        summary = db.get_daily_summary(db_path=self.test_db)
        self.assertEqual(summary["total_orders"], 3)
        self.assertEqual(summary["pending_orders"], 1)
        self.assertEqual(summary["completed_orders"], 1)
        self.assertEqual(summary["cancelled_orders"], 1)
        expected_sales = round(it1["price"] * 2 + it2["price"] * 1, 2)
        self.assertAlmostEqual(summary["total_sales"], expected_sales)

        daily_orders = db.get_daily_orders(db_path=self.test_db)
        self.assertEqual(len(daily_orders), 3)

    def test_06_prevent_ordering_unavailable_food(self) -> None:
        """Test 9: Attempt to order unavailable food and verify rejection."""
        all_items = db.get_all_menu_items(db_path=self.test_db)
        unavail_items = [it for it in all_items if it["availability"] == 0]
        self.assertTrue(len(unavail_items) >= 1, "Expected seeded unavailable item")

        ok, msg, oid = db.place_order(
            customer_name="Vikram Joshi",
            usn="1RV23CS099",
            cart_items=[{"item_id": unavail_items[0]["item_id"], "quantity": 1}],
            db_path=self.test_db,
        )
        self.assertFalse(ok)
        self.assertIsNone(oid)
        self.assertIn("unavailable", msg.lower())

    def test_07_validate_incorrect_customer_info_and_quantities(self) -> None:
        """Test 10: Validate incorrect customer name, USN, zero/negative quantities, and empty cart."""
        avail_item = db.get_all_menu_items(only_available=True, db_path=self.test_db)[0]
        valid_cart = [{"item_id": avail_item["item_id"], "quantity": 1}]

        # Invalid names
        for bad_name in ["", "A", "12345", "Aarav@123"]:
            ok, _, oid = db.place_order(bad_name, "1RV23CS001", valid_cart, db_path=self.test_db)
            self.assertFalse(ok, f"Expected bad name '{bad_name}' to fail")
            self.assertIsNone(oid)

        # Invalid USNs
        for bad_usn in ["", "123", "123456", "ABCDEF", "1RV 23CS001", "1RV-23-001"]:
            ok, _, oid = db.place_order("Aarav Sharma", bad_usn, valid_cart, db_path=self.test_db)
            self.assertFalse(ok, f"Expected bad USN '{bad_usn}' to fail")
            self.assertIsNone(oid)

        # Zero / negative quantities
        for bad_qty in [0, -1, -5]:
            ok, _, oid = db.place_order(
                "Aarav Sharma",
                "1RV23CS001",
                [{"item_id": avail_item["item_id"], "quantity": bad_qty}],
                db_path=self.test_db,
            )
            self.assertFalse(ok, f"Expected qty {bad_qty} to fail")
            self.assertIsNone(oid)

        # Empty cart
        ok_empty, _, _ = db.place_order("Aarav Sharma", "1RV23CS001", [], db_path=self.test_db)
        self.assertFalse(ok_empty)

    def test_08_edit_and_delete_protection(self) -> None:
        """Verify menu editing and FK delete protection for ordered items."""
        ok, _, new_id = db.add_menu_item("Test Lemon Tea", "Beverages", 20.0, 1, db_path=self.test_db)
        self.assertTrue(ok)

        ok_upd, _ = db.update_menu_item(new_id, "Mint Lemon Tea", "Beverages", 25.0, 1, db_path=self.test_db)
        self.assertTrue(ok_upd)
        updated = db.get_menu_item_by_id(new_id, db_path=self.test_db)
        self.assertEqual(updated["item_name"], "Mint Lemon Tea")
        self.assertEqual(updated["price"], 25.0)

        # Delete unreferenced item succeeds
        ok_del, _ = db.delete_menu_item(new_id, db_path=self.test_db)
        self.assertTrue(ok_del)

        # Delete ordered item is blocked cleanly
        ordered_item = db.get_all_menu_items(only_available=True, db_path=self.test_db)[0]
        db.place_order("Ananya Rao", "1RV23EC007", [{"item_id": ordered_item["item_id"], "quantity": 1}], db_path=self.test_db)
        ok_protected, msg = db.delete_menu_item(ordered_item["item_id"], db_path=self.test_db)
        self.assertFalse(ok_protected)
        self.assertIn("unavailable", msg.lower())

    def test_09_order_enhancements_receipt_reorder_and_queue(self) -> None:
        """Verify receipt generation, one-click reorder helper, and queue wait estimate."""
        import ui_utils

        avail_items = db.get_all_menu_items(only_available=True, db_path=self.test_db)
        it1, it2 = avail_items[0], avail_items[1]
        ok, _, oid = db.place_order(
            "Meera Kulkarni",
            "1RV23CS042",
            [
                {"item_id": it1["item_id"], "quantity": 2},
                {"item_id": it2["item_id"], "quantity": 1},
            ],
            db_path=self.test_db,
        )
        self.assertTrue(ok)
        order = db.get_order_by_id(oid, db_path=self.test_db)
        items = db.get_order_items(oid, db_path=self.test_db)

        receipt = ui_utils.generate_receipt_text(order, items)
        self.assertIn(f"#{oid}", receipt)
        self.assertIn("Meera Kulkarni", receipt)
        self.assertIn("1RV23CS042", receipt)
        self.assertIn(it1["item_name"], receipt)

        # Mark one item unavailable and test reorder cart construction
        db.toggle_item_availability(it2["item_id"], 0, db_path=self.test_db)
        live_menu = db.get_all_menu_items(db_path=self.test_db)
        cart, skipped = ui_utils.build_reorder_cart(items, live_menu)
        self.assertIn(it1["item_id"], cart)
        self.assertNotIn(it2["item_id"], cart)
        self.assertEqual(skipped, [it2["item_name"]])

        queue = db.get_queue_estimate(db_path=self.test_db)
        self.assertEqual(queue["pending"], 1)
        self.assertGreaterEqual(queue["estimated_wait_mins"], 9)


class TestAuthenticationAndRoles(unittest.TestCase):
    """Tests for separate Student and Admin authentication and role-based access."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.users_file = Path(self.tmp_dir.name) / "test_users.json"

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_student_login_and_registration(self) -> None:
        import auth

        auth.init_auth_store(self.users_file)

        # Register new valid student
        ok_reg, _, reg_info = auth.register_student(
            "Karthik Menon", "1RV24CS088", "mypass123", "mypass123", self.users_file
        )
        self.assertTrue(ok_reg)
        self.assertEqual(reg_info["usn"], "1RV24CS088")

        # Registered student login succeeds (case-insensitive USN)
        ok, _, info = auth.authenticate_student("1rv24cs088", "mypass123", self.users_file)
        self.assertTrue(ok)
        self.assertEqual(info["role"], "user")
        self.assertEqual(info["usn"], "1RV24CS088")

        # Wrong password fails
        ok_bad, _, _ = auth.authenticate_student("1RV24CS088", "wrongpass", self.users_file)
        self.assertFalse(ok_bad)

        # Duplicate USN fails
        ok_dup, _, _ = auth.register_student(
            "Karthik Duplicate", "1RV24CS088", "mypass123", "mypass123", self.users_file
        )
        self.assertFalse(ok_dup)

        # Mismatched passwords fail
        ok_mismatch, _, _ = auth.register_student(
            "Maya Iyer", "1RV24CS089", "mypass123", "other123", self.users_file
        )
        self.assertFalse(ok_mismatch)

    def test_admin_authentication(self) -> None:
        import auth

        ok, _, info = auth.authenticate_admin("admin", "admin123")
        self.assertTrue(ok)
        self.assertEqual(info["role"], "admin")

        ok_bad, _, _ = auth.authenticate_admin("admin", "wrong")
        self.assertFalse(ok_bad)


class TestStreamlitPagesRender(unittest.TestCase):
    """Smoke tests verifying all Streamlit pages render and enforce role access cleanly."""

    def test_all_pages_render_without_exception(self) -> None:
        from streamlit.testing.v1 import AppTest

        page_files = [
            "app.py",
            "pages/0_User_Login.py",
            "pages/1_Food_Menu.py",
            "pages/2_Place_Order.py",
            "pages/3_My_Orders.py",
            "pages/4_Admin_Orders.py",
            "pages/5_Sales_Report.py",
            "pages/6_Admin_Login.py",
        ]
        orig_cwd = os.getcwd()
        try:
            os.chdir(PROJECT_ROOT)
            # Logged-out rendering across all pages
            for rel_path in page_files:
                with self.subTest(mode="logged_out", page=rel_path):
                    at = AppTest.from_file(str(PROJECT_ROOT / rel_path), default_timeout=45)
                    at.run()
                    self.assertFalse(
                        at.exception,
                        f"Page {rel_path} raised exception(s): {[e.value for e in at.exception]}",
                    )

            # Authenticated Student session checks
            for rel_path in ["app.py", "pages/1_Food_Menu.py", "pages/2_Place_Order.py", "pages/3_My_Orders.py"]:
                with self.subTest(mode="student", page=rel_path):
                    at = AppTest.from_file(str(PROJECT_ROOT / rel_path), default_timeout=45)
                    at.session_state["auth_role"] = "user"
                    at.session_state["auth_user"] = {"name": "Aarav Sharma", "usn": "1RV23CS001", "role": "user"}
                    at.run()
                    self.assertFalse(at.exception)

            # Student blocked from Admin-only pages
            for admin_only in ["pages/4_Admin_Orders.py", "pages/5_Sales_Report.py"]:
                with self.subTest(mode="student_blocked", page=admin_only):
                    at = AppTest.from_file(str(PROJECT_ROOT / admin_only), default_timeout=45)
                    at.session_state["auth_role"] = "user"
                    at.session_state["auth_user"] = {"name": "Aarav Sharma", "usn": "1RV23CS001", "role": "user"}
                    at.run()
                    self.assertFalse(at.exception)
                    self.assertTrue(len(at.error) >= 1, f"Expected access denied error on {admin_only}")

            # Authenticated Admin session checks
            for rel_path in ["app.py", "pages/1_Food_Menu.py", "pages/4_Admin_Orders.py", "pages/5_Sales_Report.py"]:
                with self.subTest(mode="admin", page=rel_path):
                    at = AppTest.from_file(str(PROJECT_ROOT / rel_path), default_timeout=45)
                    at.session_state["auth_role"] = "admin"
                    at.session_state["auth_user"] = {"name": "Canteen Administrator", "username": "admin", "role": "admin"}
                    at.run()
                    self.assertFalse(at.exception)

            # Regression test: My Orders searching USN that overlaps with Order ID tab
            at_my = AppTest.from_file(str(PROJECT_ROOT / "pages/3_My_Orders.py"), default_timeout=45)
            at_my.session_state["auth_role"] = "user"
            at_my.session_state["auth_user"] = {"name": "Aarav Sharma", "usn": "1RV23CS001", "role": "user"}
            at_my.run()
            at_my.text_input(key="my_orders_usn").input("1RV23CS001").run()
            self.assertFalse(
                at_my.exception,
                f"My Orders USN lookup raised exception(s): {[e.value for e in at_my.exception]}",
            )

            # Interactive Admin Login page test
            at_adm = AppTest.from_file(str(PROJECT_ROOT / "pages/6_Admin_Login.py"), default_timeout=45)
            at_adm.run()
            at_adm.text_input(key="admin_login_user").input("admin")
            at_adm.text_input(key="admin_login_pwd").input("admin123")
            at_adm.button[0].click().run()
            self.assertFalse(at_adm.exception)
            self.assertEqual(at_adm.session_state["auth_role"], "admin")

            # Interactive Student Sign-Up & Sign-In test (isolated users.json)
            import auth
            with tempfile.TemporaryDirectory() as tmp_u_dir:
                orig_users_file = auth.USERS_FILE
                auth.USERS_FILE = Path(tmp_u_dir) / "ui_users.json"
                try:
                    at_usr = AppTest.from_file(str(PROJECT_ROOT / "pages/0_User_Login.py"), default_timeout=45)
                    at_usr.run()
                    at_usr.text_input(key="student_reg_name").input("Maya Rao")
                    at_usr.text_input(key="student_reg_usn").input("1RV24CS101")
                    at_usr.text_input(key="student_reg_pwd").input("secret123")
                    at_usr.text_input(key="student_reg_confirm").input("secret123")
                    at_usr.button[1].click().run()
                    self.assertFalse(at_usr.exception)
                    self.assertEqual(at_usr.session_state["auth_role"], "user")
                    self.assertEqual(at_usr.session_state["auth_user"]["usn"], "1RV24CS101")

                    # Sign in again as the registered student on a fresh session
                    at_login = AppTest.from_file(str(PROJECT_ROOT / "pages/0_User_Login.py"), default_timeout=45)
                    at_login.run()
                    at_login.text_input(key="student_login_usn").input("1RV24CS101")
                    at_login.text_input(key="student_login_pwd").input("secret123")
                    at_login.button[0].click().run()
                    self.assertFalse(at_login.exception)
                    self.assertEqual(at_login.session_state["auth_role"], "user")
                    self.assertEqual(at_login.session_state["auth_user"]["name"], "Maya Rao")
                finally:
                    auth.USERS_FILE = orig_users_file
        finally:
            os.chdir(orig_cwd)


if __name__ == "__main__":
    unittest.main()
