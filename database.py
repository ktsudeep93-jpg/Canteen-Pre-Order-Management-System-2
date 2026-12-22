"""
database.py
-----------
SQLite database layer for the Canteen Pre-Order Management System.

Manages connection handling, table creation, foreign key integrity,
validation helpers, CRUD operations for menu items and orders,
and daily sales / analytics queries.
"""

from __future__ import annotations

from contextlib import contextmanager
import re
import sqlite3
from pathlib import Path
from typing import Any, Iterator

# Always resolve canteen.db relative to this file's directory
DB_PATH = Path(__file__).resolve().parent / "canteen.db"

# Standard categories and allowed order statuses
DEFAULT_CATEGORIES: list[str] = [
    "Breakfast",
    "Snacks",
    "Main Course",
    "Beverages",
    "Desserts",
]

ORDER_STATUSES: list[str] = [
    "Pending",
    "Preparing",
    "Ready for Pickup",
    "Completed",
    "Cancelled",
]

# Initial sample menu items inserted on first database setup
SAMPLE_MENU_ITEMS: list[tuple[str, str, float, int]] = [
    ("Masala Dosa", "Breakfast", 50.0, 1),
    ("Idli Vada Combo", "Breakfast", 40.0, 1),
    ("Kanda Poha", "Breakfast", 30.0, 1),
    ("Bread Omelette", "Breakfast", 45.0, 1),
    ("Samosa (2 pcs)", "Snacks", 25.0, 1),
    ("Veg Puff", "Snacks", 25.0, 1),
    ("Paneer Frankie Roll", "Snacks", 70.0, 1),
    ("Crispy French Fries", "Snacks", 60.0, 1),
    ("Veg Fried Rice", "Main Course", 80.0, 1),
    ("Chole Bhature", "Main Course", 85.0, 1),
    ("Rajma Chawal Bowl", "Main Course", 75.0, 1),
    ("Paneer Butter Masala & Naan", "Main Course", 120.0, 1),
    ("Masala Chai", "Beverages", 15.0, 1),
    ("Filter Coffee", "Beverages", 20.0, 1),
    ("Cold Coffee", "Beverages", 55.0, 1),
    ("Mango Lassi", "Beverages", 50.0, 1),
    ("Gulab Jamun (2 pcs)", "Desserts", 35.0, 1),
    ("Chocolate Brownie", "Desserts", 65.0, 1),
    ("Seasonal Fruit Bowl", "Desserts", 45.0, 0),  # Unavailable sample item
]


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """
    Context manager yielding a SQLite connection with Row factory and Foreign Keys enabled.
    Automatically commits on success, rolls back on exception, and always closes the connection.
    """
    target_path = Path(db_path) if db_path is not None else DB_PATH
    conn = sqlite3.connect(target_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        # SQLite requires enabling foreign key enforcement per connection
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(seed_sample_data: bool = True, db_path: Path | str | None = None) -> None:
    """
    Create the required database tables (menu_items, orders, order_items)
    if they do not exist, and optionally seed sample menu items if empty.
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()

            # Table 1: menu_items
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS menu_items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    price REAL NOT NULL CHECK (price > 0),
                    availability INTEGER DEFAULT 1 CHECK (availability IN (0, 1))
                );
                """
            )

            # Table 2: orders
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    usn TEXT NOT NULL,
                    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    total_amount REAL NOT NULL CHECK (total_amount >= 0),
                    status TEXT DEFAULT 'Pending' CHECK (
                        status IN ('Pending', 'Preparing', 'Ready for Pickup', 'Completed', 'Cancelled')
                    )
                );
                """
            )

            # Table 3: order_items
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS order_items (
                    order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    item_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL CHECK (quantity > 0),
                    item_price REAL NOT NULL CHECK (item_price >= 0),
                    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
                    FOREIGN KEY (item_id) REFERENCES menu_items(item_id) ON DELETE RESTRICT
                );
                """
            )

            # Seed sample menu items only when menu_items is completely empty
            if seed_sample_data:
                count_row = cursor.execute(
                    "SELECT COUNT(*) AS cnt FROM menu_items;"
                ).fetchone()
                if count_row and count_row["cnt"] == 0:
                    cursor.executemany(
                        """
                        INSERT INTO menu_items (item_name, category, price, availability)
                        VALUES (?, ?, ?, ?);
                        """,
                        SAMPLE_MENU_ITEMS,
                    )

            conn.commit()
    except sqlite3.Error as exc:
        raise RuntimeError(f"Database initialization failed: {exc}") from exc


# ---------------------------------------------------------------------------
# Input Validation Helpers
# ---------------------------------------------------------------------------

def validate_customer_name(name: str) -> tuple[bool, str]:
    """Validate that a student/customer name is realistic and non-empty."""
    cleaned = name.strip() if isinstance(name, str) else ""
    if len(cleaned) < 2:
        return False, "Customer name must be at least 2 characters long."
    if len(cleaned) > 60:
        return False, "Customer name must be 60 characters or fewer."
    if not re.fullmatch(r"[A-Za-z][A-Za-z\s.\-']*", cleaned):
        return (
            False,
            "Customer name should contain only letters, spaces, dots, apostrophes, or hyphens.",
        )
    return True, cleaned


def validate_usn(usn: str) -> tuple[bool, str]:
    """
    Validate University Seat Number (USN).
    Expected: 5-20 alphanumeric characters containing at least one letter and one digit,
    e.g., 1RV23CS001, 4MW22AI045, CS202401.
    """
    cleaned = usn.strip().upper() if isinstance(usn, str) else ""
    if not cleaned:
        return False, "USN is required."
    if not re.fullmatch(r"[A-Z0-9]{5,20}", cleaned):
        return (
            False,
            "USN must be 5 to 20 alphanumeric characters with no spaces or special symbols (e.g., 1RV23CS001).",
        )
    if not (any(ch.isalpha() for ch in cleaned) and any(ch.isdigit() for ch in cleaned)):
        return (
            False,
            "USN must contain both letters and numbers (e.g., 1RV23CS001).",
        )
    return True, cleaned


def validate_menu_item_input(
    item_name: str, category: str, price: float
) -> tuple[bool, str]:
    """Validate food item details before adding or updating."""
    clean_name = item_name.strip() if isinstance(item_name, str) else ""
    clean_cat = category.strip() if isinstance(category, str) else ""

    if len(clean_name) < 2 or len(clean_name) > 80:
        return False, "Item name must be between 2 and 80 characters."
    if not clean_cat or len(clean_cat) > 40:
        return False, "Category is required and must be 40 characters or fewer."
    try:
        numeric_price = float(price)
    except (TypeError, ValueError):
        return False, "Price must be a valid number."
    if numeric_price <= 0:
        return False, "Price must be greater than ₹0."
    if numeric_price > 10000:
        return False, "Price seems unusually high (max ₹10,000)."
    return True, "Valid"


# ---------------------------------------------------------------------------
# Menu Items CRUD Operations
# ---------------------------------------------------------------------------

def get_categories(db_path: Path | str | None = None) -> list[str]:
    """Return all categories present in menu_items combined with defaults."""
    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(
                "SELECT DISTINCT category FROM menu_items ORDER BY category ASC;"
            ).fetchall()
        db_categories = [row["category"] for row in rows]
        # Preserve default ordering first, then any custom categories
        ordered = [cat for cat in DEFAULT_CATEGORIES if cat in db_categories]
        for cat in db_categories:
            if cat not in ordered:
                ordered.append(cat)
        return ordered if ordered else DEFAULT_CATEGORIES.copy()
    except sqlite3.Error:
        return DEFAULT_CATEGORIES.copy()


def get_all_menu_items(
    category: str | None = None,
    search_query: str = "",
    only_available: bool = False,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch menu items filtered optionally by category, name search query,
    and availability status.
    """
    query = """
        SELECT item_id, item_name, category, price, availability
        FROM menu_items
        WHERE 1 = 1
    """
    params: list[Any] = []

    if category and category != "All":
        query += " AND category = ?"
        params.append(category)

    if search_query and search_query.strip():
        query += " AND LOWER(item_name) LIKE ?"
        params.append(f"%{search_query.strip().lower()}%")

    if only_available:
        query += " AND availability = 1"

    query += " ORDER BY category ASC, item_name ASC;"

    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to retrieve menu items: {exc}") from exc


def get_menu_item_by_id(
    item_id: int, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a single menu item by its ID."""
    try:
        with get_connection(db_path) as conn:
            row = conn.execute(
                """
                SELECT item_id, item_name, category, price, availability
                FROM menu_items
                WHERE item_id = ?;
                """,
                (item_id,),
            ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to fetch menu item: {exc}") from exc


def add_menu_item(
    item_name: str,
    category: str,
    price: float,
    availability: int = 1,
    db_path: Path | str | None = None,
) -> tuple[bool, str, int | None]:
    """Add a new food item to menu_items after validating inputs."""
    is_valid, msg = validate_menu_item_input(item_name, category, price)
    if not is_valid:
        return False, msg, None

    clean_name = item_name.strip()
    clean_cat = category.strip()
    clean_price = round(float(price), 2)
    clean_avail = 1 if int(availability) == 1 else 0

    try:
        with get_connection(db_path) as conn:
            existing = conn.execute(
                "SELECT item_id FROM menu_items WHERE LOWER(item_name) = LOWER(?);",
                (clean_name,),
            ).fetchone()
            if existing:
                return False, f"'{clean_name}' already exists on the menu.", None

            cursor = conn.execute(
                """
                INSERT INTO menu_items (item_name, category, price, availability)
                VALUES (?, ?, ?, ?);
                """,
                (clean_name, clean_cat, clean_price, clean_avail),
            )
            conn.commit()
            return True, f"Added '{clean_name}' successfully!", cursor.lastrowid
    except sqlite3.Error as exc:
        return False, f"Database error while adding item: {exc}", None


def update_menu_item(
    item_id: int,
    item_name: str,
    category: str,
    price: float,
    availability: int,
    db_path: Path | str | None = None,
) -> tuple[bool, str]:
    """Update an existing menu item's name, category, price, and availability."""
    is_valid, msg = validate_menu_item_input(item_name, category, price)
    if not is_valid:
        return False, msg

    clean_name = item_name.strip()
    clean_cat = category.strip()
    clean_price = round(float(price), 2)
    clean_avail = 1 if int(availability) == 1 else 0

    try:
        with get_connection(db_path) as conn:
            duplicate = conn.execute(
                """
                SELECT item_id FROM menu_items
                WHERE LOWER(item_name) = LOWER(?) AND item_id != ?;
                """,
                (clean_name, item_id),
            ).fetchone()
            if duplicate:
                return False, f"Another menu item named '{clean_name}' already exists."

            cursor = conn.execute(
                """
                UPDATE menu_items
                SET item_name = ?, category = ?, price = ?, availability = ?
                WHERE item_id = ?;
                """,
                (clean_name, clean_cat, clean_price, clean_avail, item_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Menu item not found."
            return True, f"Updated '{clean_name}' successfully!"
    except sqlite3.Error as exc:
        return False, f"Database error while updating item: {exc}"


def toggle_item_availability(
    item_id: int, availability: int, db_path: Path | str | None = None
) -> tuple[bool, str]:
    """Quickly mark a menu item as Available (1) or Unavailable (0)."""
    clean_avail = 1 if int(availability) == 1 else 0
    try:
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                "UPDATE menu_items SET availability = ? WHERE item_id = ?;",
                (clean_avail, item_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Menu item not found."
            status_label = "Available" if clean_avail == 1 else "Unavailable"
            return True, f"Item marked as {status_label}."
    except sqlite3.Error as exc:
        return False, f"Database error while updating availability: {exc}"


def delete_menu_item(
    item_id: int, db_path: Path | str | None = None
) -> tuple[bool, str]:
    """
    Delete a menu item if it is not referenced in any historical order.
    Preserves referential integrity for sales reporting.
    """
    try:
        with get_connection(db_path) as conn:
            referenced = conn.execute(
                "SELECT COUNT(*) AS cnt FROM order_items WHERE item_id = ?;",
                (item_id,),
            ).fetchone()
            if referenced and referenced["cnt"] > 0:
                return (
                    False,
                    "Cannot delete this item because it appears in past orders. "
                    "Please mark it as Unavailable instead to preserve order history.",
                )

            cursor = conn.execute(
                "DELETE FROM menu_items WHERE item_id = ?;",
                (item_id,),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, "Menu item not found."
            return True, "Menu item deleted successfully."
    except sqlite3.IntegrityError:
        return (
            False,
            "Cannot delete this item because it is linked to existing orders.",
        )
    except sqlite3.Error as exc:
        return False, f"Database error while deleting item: {exc}"


# ---------------------------------------------------------------------------
# Order Placement, Retrieval, and Status Management
# ---------------------------------------------------------------------------

def place_order(
    customer_name: str,
    usn: str,
    cart_items: list[dict[str, Any]],
    db_path: Path | str | None = None,
) -> tuple[bool, str, int | None]:
    """
    Validate customer details and cart items, verify live item availability
    and prices in SQLite, and insert into orders + order_items atomically.

    Expected cart_items format: [{"item_id": int, "quantity": int}, ...]
    """
    valid_name, name_or_err = validate_customer_name(customer_name)
    if not valid_name:
        return False, name_or_err, None

    valid_usn, usn_or_err = validate_usn(usn)
    if not valid_usn:
        return False, usn_or_err, None

    if not cart_items:
        return False, "Your cart is empty. Please add at least one food item.", None

    # Consolidate duplicate item IDs in cart and validate quantities
    consolidated_qty: dict[int, int] = {}
    for entry in cart_items:
        try:
            item_id = int(entry["item_id"])
            qty = int(entry["quantity"])
        except (KeyError, TypeError, ValueError):
            return False, "Invalid cart item format.", None

        if qty <= 0:
            return False, "Item quantity must be at least 1 (zero or negative quantities are not allowed).", None
        if qty > 50:
            return False, "Maximum quantity per item in a single order is 50.", None

        consolidated_qty[item_id] = consolidated_qty.get(item_id, 0) + qty

    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            verified_lines: list[tuple[int, int, float]] = []
            total_amount = 0.0

            # Verify every item against live DB state before creating the order
            for item_id, qty in consolidated_qty.items():
                menu_row = cursor.execute(
                    """
                    SELECT item_id, item_name, price, availability
                    FROM menu_items
                    WHERE item_id = ?;
                    """,
                    (item_id,),
                ).fetchone()

                if not menu_row:
                    return False, f"Menu item ID {item_id} does not exist.", None
                if int(menu_row["availability"]) != 1:
                    return (
                        False,
                        f"'{menu_row['item_name']}' is currently unavailable and cannot be ordered.",
                        None,
                    )

                unit_price = round(float(menu_row["price"]), 2)
                total_amount += unit_price * qty
                verified_lines.append((item_id, qty, unit_price))

            total_amount = round(total_amount, 2)

            # Insert master order record
            order_cursor = cursor.execute(
                """
                INSERT INTO orders (customer_name, usn, total_amount, status)
                VALUES (?, ?, ?, 'Pending');
                """,
                (name_or_err, usn_or_err, total_amount),
            )
            order_id = order_cursor.lastrowid

            # Insert each item into order_items
            for item_id, qty, unit_price in verified_lines:
                cursor.execute(
                    """
                    INSERT INTO order_items (order_id, item_id, quantity, item_price)
                    VALUES (?, ?, ?, ?);
                    """,
                    (order_id, item_id, qty, unit_price),
                )

            conn.commit()
            return True, f"Order #{order_id} placed successfully!", order_id
    except sqlite3.Error as exc:
        return False, f"Database error while placing order: {exc}", None


def get_order_by_id(
    order_id: int, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a single order header with localized timestamp."""
    try:
        with get_connection(db_path) as conn:
            row = conn.execute(
                """
                SELECT
                    order_id,
                    customer_name,
                    usn,
                    DATETIME(order_date, 'localtime') AS order_date,
                    total_amount,
                    status
                FROM orders
                WHERE order_id = ?;
                """,
                (order_id,),
            ).fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to retrieve order #{order_id}: {exc}") from exc


def get_order_items(
    order_id: int, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Fetch all line items belonging to an order, joined with menu item names."""
    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    oi.order_item_id,
                    oi.order_id,
                    oi.item_id,
                    m.item_name,
                    m.category,
                    m.availability,
                    oi.quantity,
                    oi.item_price,
                    ROUND(oi.quantity * oi.item_price, 2) AS subtotal
                FROM order_items oi
                JOIN menu_items m ON oi.item_id = m.item_id
                WHERE oi.order_id = ?
                ORDER BY oi.order_item_id ASC;
                """,
                (order_id,),
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to retrieve items for order #{order_id}: {exc}") from exc


def get_all_orders(
    status_filter: str | None = None,
    search_query: str = "",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Fetch all orders (newest first) with item counts and optional filters."""
    query = """
        SELECT
            o.order_id,
            o.customer_name,
            o.usn,
            DATETIME(o.order_date, 'localtime') AS order_date,
            o.total_amount,
            o.status,
            COALESCE(SUM(oi.quantity), 0) AS total_items
        FROM orders o
        LEFT JOIN order_items oi ON o.order_id = oi.order_id
        WHERE 1 = 1
    """
    params: list[Any] = []

    if status_filter and status_filter != "All":
        query += " AND o.status = ?"
        params.append(status_filter)

    if search_query and search_query.strip():
        q = search_query.strip().lower()
        query += (
            " AND (LOWER(o.customer_name) LIKE ? OR LOWER(o.usn) LIKE ? "
            "OR CAST(o.order_id AS TEXT) LIKE ?)"
        )
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

    query += " GROUP BY o.order_id ORDER BY o.order_id DESC;"

    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to retrieve orders: {exc}") from exc


def get_orders_by_usn(
    usn: str, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Fetch all orders placed by a specific student USN (case-insensitive)."""
    clean_usn = usn.strip().upper()
    if not clean_usn:
        return []
    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    o.order_id,
                    o.customer_name,
                    o.usn,
                    DATETIME(o.order_date, 'localtime') AS order_date,
                    o.total_amount,
                    o.status,
                    COALESCE(SUM(oi.quantity), 0) AS total_items
                FROM orders o
                LEFT JOIN order_items oi ON o.order_id = oi.order_id
                WHERE UPPER(o.usn) = ?
                GROUP BY o.order_id
                ORDER BY o.order_id DESC;
                """,
                (clean_usn,),
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to retrieve orders for USN {clean_usn}: {exc}") from exc


def update_order_status(
    order_id: int, new_status: str, db_path: Path | str | None = None
) -> tuple[bool, str]:
    """Update the status of an order using allowed workflow statuses."""
    if new_status not in ORDER_STATUSES:
        return False, f"Invalid status '{new_status}'. Allowed: {', '.join(ORDER_STATUSES)}."

    try:
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                "UPDATE orders SET status = ? WHERE order_id = ?;",
                (new_status, order_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return False, f"Order #{order_id} was not found."
            return True, f"Order #{order_id} status updated to '{new_status}'."
    except sqlite3.Error as exc:
        return False, f"Database error while updating order status: {exc}"


# ---------------------------------------------------------------------------
# Analytics, Daily Orders & Sales Reporting
# ---------------------------------------------------------------------------

def get_daily_summary(
    target_date: str | None = None, db_path: Path | str | None = None
) -> dict[str, Any]:
    """
    Return aggregated order and sales metrics for today (local time)
    or a specific YYYY-MM-DD local date.
    """
    date_expr = "DATE(?)" if target_date else "DATE('now', 'localtime')"
    params: tuple[Any, ...] = (target_date,) if target_date else ()

    try:
        with get_connection(db_path) as conn:
            row = conn.execute(
                f"""
                SELECT
                    COUNT(*) AS total_orders,
                    COALESCE(SUM(CASE WHEN status != 'Cancelled' THEN total_amount ELSE 0 END), 0.0) AS total_sales,
                    COALESCE(SUM(CASE WHEN status = 'Completed' THEN total_amount ELSE 0 END), 0.0) AS completed_sales,
                    COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS pending_orders,
                    COALESCE(SUM(CASE WHEN status = 'Preparing' THEN 1 ELSE 0 END), 0) AS preparing_orders,
                    COALESCE(SUM(CASE WHEN status = 'Ready for Pickup' THEN 1 ELSE 0 END), 0) AS ready_orders,
                    COALESCE(SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END), 0) AS completed_orders,
                    COALESCE(SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END), 0) AS cancelled_orders
                FROM orders
                WHERE DATE(order_date, 'localtime') = {date_expr};
                """,
                params,
            ).fetchone()

        data = dict(row) if row else {}
        return {
            "total_orders": int(data.get("total_orders", 0)),
            "total_sales": round(float(data.get("total_sales", 0.0)), 2),
            "completed_sales": round(float(data.get("completed_sales", 0.0)), 2),
            "pending_orders": int(data.get("pending_orders", 0)),
            "preparing_orders": int(data.get("preparing_orders", 0)),
            "ready_orders": int(data.get("ready_orders", 0)),
            "completed_orders": int(data.get("completed_orders", 0)),
            "cancelled_orders": int(data.get("cancelled_orders", 0)),
        }
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to calculate daily summary: {exc}") from exc


def get_daily_orders(
    target_date: str | None = None, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Fetch all orders placed on today's local date (or target_date)."""
    date_expr = "DATE(?)" if target_date else "DATE('now', 'localtime')"
    params: tuple[Any, ...] = (target_date,) if target_date else ()

    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    o.order_id,
                    o.customer_name,
                    o.usn,
                    DATETIME(o.order_date, 'localtime') AS order_date,
                    o.total_amount,
                    o.status,
                    COALESCE(SUM(oi.quantity), 0) AS total_items
                FROM orders o
                LEFT JOIN order_items oi ON o.order_id = oi.order_id
                WHERE DATE(o.order_date, 'localtime') = {date_expr}
                GROUP BY o.order_id
                ORDER BY o.order_id DESC;
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to retrieve daily orders: {exc}") from exc


def get_sales_by_date(
    days: int = 14, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Return daily non-cancelled sales and order counts for the past N days."""
    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    DATE(order_date, 'localtime') AS sale_date,
                    COUNT(*) AS order_count,
                    ROUND(COALESCE(SUM(CASE WHEN status != 'Cancelled' THEN total_amount ELSE 0 END), 0.0), 2) AS total_sales
                FROM orders
                WHERE DATE(order_date, 'localtime') >= DATE('now', 'localtime', ?)
                GROUP BY DATE(order_date, 'localtime')
                ORDER BY sale_date ASC;
                """,
                (f"-{max(int(days) - 1, 0)} days",),
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to fetch sales trend: {exc}") from exc


def get_sales_by_category(
    target_date: str | None = None, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Return revenue and units sold grouped by food category (excluding Cancelled orders)."""
    date_filter = ""
    params: list[Any] = []
    if target_date:
        date_filter = "AND DATE(o.order_date, 'localtime') = DATE(?)"
        params.append(target_date)

    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    m.category,
                    COALESCE(SUM(oi.quantity), 0) AS units_sold,
                    ROUND(COALESCE(SUM(oi.quantity * oi.item_price), 0.0), 2) AS revenue
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.order_id
                JOIN menu_items m ON oi.item_id = m.item_id
                WHERE o.status != 'Cancelled' {date_filter}
                GROUP BY m.category
                ORDER BY revenue DESC;
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to fetch category sales: {exc}") from exc


def get_top_selling_items(
    limit: int = 10,
    target_date: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Return top-selling menu items by quantity sold (excluding Cancelled orders)."""
    date_filter = ""
    params: list[Any] = []
    if target_date:
        date_filter = "AND DATE(o.order_date, 'localtime') = DATE(?)"
        params.append(target_date)
    params.append(int(limit))

    try:
        with get_connection(db_path) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    m.item_id,
                    m.item_name,
                    m.category,
                    SUM(oi.quantity) AS total_quantity,
                    ROUND(SUM(oi.quantity * oi.item_price), 2) AS total_revenue
                FROM order_items oi
                JOIN orders o ON oi.order_id = o.order_id
                JOIN menu_items m ON oi.item_id = m.item_id
                WHERE o.status != 'Cancelled' {date_filter}
                GROUP BY m.item_id, m.item_name, m.category
                ORDER BY total_quantity DESC, total_revenue DESC
                LIMIT ?;
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to fetch top-selling items: {exc}") from exc


def get_queue_estimate(db_path: Path | str | None = None) -> dict[str, int]:
    """
    Estimate current kitchen queue size and prep wait time in minutes
    from today's active Pending & Preparing orders.
    """
    try:
        with get_connection(db_path) as conn:
            row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS pending,
                    COALESCE(SUM(CASE WHEN status = 'Preparing' THEN 1 ELSE 0 END), 0) AS preparing,
                    COALESCE(SUM(CASE WHEN status = 'Ready for Pickup' THEN 1 ELSE 0 END), 0) AS ready
                FROM orders
                WHERE DATE(order_date, 'localtime') = DATE('now', 'localtime');
                """
            ).fetchone()
        pending = int(row["pending"]) if row else 0
        preparing = int(row["preparing"]) if row else 0
        ready = int(row["ready"]) if row else 0
        active = pending + preparing
        estimated_mins = 5 + (pending * 4) + (preparing * 2)
        return {
            "pending": pending,
            "preparing": preparing,
            "ready": ready,
            "active_queue": active,
            "estimated_wait_mins": estimated_mins,
        }
    except sqlite3.Error:
        return {
            "pending": 0,
            "preparing": 0,
            "ready": 0,
            "active_queue": 0,
            "estimated_wait_mins": 5,
        }
