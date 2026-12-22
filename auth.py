"""
auth.py
-------
Role-based authentication module for CampusBite Canteen Pre-Order Management System.

Supports:
- Separate Student (User) authentication & registration stored in users.json
  using salted PBKDF2-HMAC-SHA256 password hashing.
- Separate Canteen Administrator authentication using constant-time comparison.
- Keeps canteen.db strictly focused on the 3 core tables (menu_items, orders, order_items).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path
from typing import Any

import database as db

USERS_FILE = Path(__file__).resolve().parent / "users.json"

ADMIN_USERNAME = os.environ.get("CANTEEN_ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("CANTEEN_ADMIN_PASSWORD", "admin123")


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, expected_hash_hex: str) -> bool:
    """Verify a plaintext password against a stored salt and PBKDF2 hex digest."""
    if not password or not salt_hex or not expected_hash_hex:
        return False
    _, computed_hex = hash_password(password, salt_hex=salt_hex)
    return hmac.compare_digest(computed_hex, expected_hash_hex)


def _load_users(users_file: Path | str | None = None) -> dict[str, dict[str, Any]]:
    path = Path(users_file) if users_file is not None else USERS_FILE
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_users(users: dict[str, dict[str, Any]], users_file: Path | str | None = None) -> None:
    path = Path(users_file) if users_file is not None else USERS_FILE
    path.write_text(json.dumps(users, indent=2), encoding="utf-8")


def init_auth_store(users_file: Path | str | None = None) -> None:
    """Initialize users.json as an empty student store if it does not exist."""
    path = Path(users_file) if users_file is not None else USERS_FILE
    if path.exists():
        return
    _save_users({}, path)


def register_student(
    name: str,
    usn: str,
    password: str,
    confirm_password: str,
    users_file: Path | str | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Register a new student account after validating name, USN, and password."""
    init_auth_store(users_file)

    valid_name, name_or_err = db.validate_customer_name(name)
    if not valid_name:
        return False, name_or_err, None

    valid_usn, usn_or_err = db.validate_usn(usn)
    if not valid_usn:
        return False, usn_or_err, None

    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long.", None
    if password != confirm_password:
        return False, "Passwords do not match.", None

    users = _load_users(users_file)
    if usn_or_err in users:
        return False, f"An account for USN '{usn_or_err}' already exists. Please sign in instead.", None

    salt_hex, hash_hex = hash_password(password)
    users[usn_or_err] = {
        "name": name_or_err,
        "usn": usn_or_err,
        "salt": salt_hex,
        "password_hash": hash_hex,
    }
    _save_users(users, users_file)

    user_info = {"name": name_or_err, "usn": usn_or_err, "role": "user"}
    return True, f"Account created for {name_or_err} ({usn_or_err})!", user_info


def authenticate_student(
    usn: str,
    password: str,
    users_file: Path | str | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Authenticate an existing student using USN and password."""
    init_auth_store(users_file)
    clean_usn = usn.strip().upper() if isinstance(usn, str) else ""
    if not clean_usn or not password:
        return False, "Please enter both your USN and password.", None

    users = _load_users(users_file)
    record = users.get(clean_usn)
    if not record or not verify_password(password, record.get("salt", ""), record.get("password_hash", "")):
        return False, "Invalid USN or password. Please try again or register a new student account.", None

    user_info = {
        "name": record["name"],
        "usn": record["usn"],
        "role": "user",
    }
    return True, f"Welcome back, {record['name']}!", user_info


def authenticate_admin(username: str, password: str) -> tuple[bool, str, dict[str, Any] | None]:
    """Authenticate a canteen administrator using username and password."""
    clean_user = username.strip() if isinstance(username, str) else ""
    if not clean_user or not password:
        return False, "Please enter both administrator username and password.", None

    valid_user = hmac.compare_digest(clean_user, ADMIN_USERNAME)
    valid_pass = hmac.compare_digest(password, ADMIN_PASSWORD)
    if not (valid_user and valid_pass):
        return False, "Invalid administrator credentials.", None

    admin_info = {
        "name": "Canteen Administrator",
        "username": ADMIN_USERNAME,
        "role": "admin",
    }
    return True, "Administrator login successful!", admin_info
