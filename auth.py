"""
auth.py
Login/signup system using MySQL (code_learn database).
Supports login by username or email, a "Remember Me" session that
expires after 30 days, and a separate admin password.
"""

import hashlib
import os
import binascii
from datetime import datetime, timedelta

import mysql.connector
from db import get_connection

SESSION_DURATION_DAYS = 30
DEFAULT_ADMIN_PASSWORD = os.getenv("CODELEARN_ADMIN_PASSWORD")


def _hash_password(password, salt=None):
    """Returns (salt_hex, hash_hex) for the given password."""
    if salt is None:
        salt = os.urandom(16)
    elif isinstance(salt, str):
        salt = binascii.unhexlify(salt)

    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return binascii.hexlify(salt).decode(), binascii.hexlify(pwd_hash).decode()


def _fetch_one(sql, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchone()
    finally:
        conn.close()


def _execute(sql, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def _find_username_by_email(email):
    """Looks up a username by email (case-insensitive)."""
    email = email.strip().lower()
    if not email:
        return None
    row = _fetch_one("SELECT username FROM users WHERE LOWER(email) = %s", (email,))
    return row[0] if row else None


def create_user(username, password, email=""):
    """Adds a new user. Returns (success: bool, message: str)."""
    username = username.strip()
    email = email.strip()

    if not username or not password:
        return False, "Username and password cannot be empty."

    if _fetch_one("SELECT 1 FROM users WHERE username = %s", (username,)):
        return False, "This username already exists."

    if email and _find_username_by_email(email):
        return False, "An account with this email already exists."

    salt_hex, hash_hex = _hash_password(password)
    try:
        # email is UNIQUE, so an empty email must be stored as NULL
        _execute(
            "INSERT INTO users (username, email, salt, password_hash, xp, streak, last_activity_date) "
            "VALUES (%s, %s, %s, %s, 0, 0, NULL)",
            (username, email or None, salt_hex, hash_hex),
        )
    except mysql.connector.IntegrityError:
        return False, "This username or email already exists."
    return True, "Account created successfully."


def verify_login(identifier, password):
    """Login with username or email. Returns (success, message, username or None)."""
    identifier = identifier.strip()

    row = _fetch_one(
        "SELECT username, salt, password_hash FROM users WHERE username = %s",
        (identifier,),
    )
    if not row:
        found = _find_username_by_email(identifier)
        if found:
            row = _fetch_one(
                "SELECT username, salt, password_hash FROM users WHERE username = %s",
                (found,),
            )
    if not row:
        return False, "No account found with this username or email.", None

    username, salt, stored_hash = row
    _, hash_hex = _hash_password(password, salt=salt)
    if hash_hex == stored_hash:
        return True, "Login successful.", username
    return False, "Incorrect password.", None


# ---------------------------------------------------------------------------
# "Remember Me" session. The app_session table keeps one row (id = 1).
# ---------------------------------------------------------------------------

def save_session(username):
    """Remembers the logged-in user with the current time."""
    _execute(
        "REPLACE INTO app_session (id, logged_in_user, saved_at) VALUES (1, %s, %s)",
        (username, datetime.now()),
    )


def load_session():
    """Returns the remembered username if the session is under 30 days old."""
    try:
        row = _fetch_one("SELECT logged_in_user, saved_at FROM app_session WHERE id = 1")
    except mysql.connector.Error:
        return None
    if not row:
        return None

    username, saved_at = row
    if datetime.now() - saved_at > timedelta(days=SESSION_DURATION_DAYS):
        clear_session()
        return None
    return username


def clear_session():
    """Forgets the remembered user (called on logout)."""
    _execute("DELETE FROM app_session WHERE id = 1")


# ---------------------------------------------------------------------------
# Admin password. The admin_config table keeps one row (id = 1).
# ---------------------------------------------------------------------------

def _ensure_admin_config():
    """Creates the admin password row if it does not exist."""
    if not _fetch_one("SELECT 1 FROM admin_config WHERE id = 1"):
        if not DEFAULT_ADMIN_PASSWORD:
            raise RuntimeError(
                "Please set the CODELEARN_ADMIN_PASSWORD environment variable."
            )

        salt_hex, hash_hex = _hash_password(DEFAULT_ADMIN_PASSWORD)
        _execute(
            "INSERT INTO admin_config (id, salt, password_hash) VALUES (1, %s, %s)",
            (salt_hex, hash_hex),
        )

def verify_admin_password(password):
    """Returns True if the password matches the stored admin password."""
    _ensure_admin_config()
    salt, stored_hash = _fetch_one("SELECT salt, password_hash FROM admin_config WHERE id = 1")
    _, hash_hex = _hash_password(password, salt=salt)
    return hash_hex == stored_hash


def set_admin_password(new_password):
    """Changes the admin password."""
    salt_hex, hash_hex = _hash_password(new_password)
    _execute(
        "REPLACE INTO admin_config (id, salt, password_hash) VALUES (1, %s, %s)",
        (salt_hex, hash_hex),
    )