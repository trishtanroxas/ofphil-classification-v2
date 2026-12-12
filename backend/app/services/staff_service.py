"""Persistent accounts provisioned through Staff Roles."""

import sqlite3
from contextlib import closing
from uuid import uuid4

from app.core.paths import STORAGE_DIR

STAFF_DB = STORAGE_DIR / "staff_accounts.db"
STAFF_ID_PREFIX = "STF-MANAGED-"
BUILT_IN_ACCOUNTS = {
    "admin": ("account", "admin_sys", "STF-ADM-0001"),
    "msw": ("msw_account", "msw_lead", "STF-MSW-0012"),
    "nurse": ("nurse_account", "nurse_desk", "STF-NUR-0044"),
}


def _connect() -> sqlite3.Connection:
    STAFF_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(STAFF_DB, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS staff_accounts (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('admin', 'msw', 'nurse')),
                status TEXT NOT NULL CHECK (status IN ('Active', 'Suspended')),
                department TEXT NOT NULL,
                contactNumber TEXT NOT NULL,
                licenseNo TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                auth_version INTEGER NOT NULL DEFAULT 1
            )
        """)
    except sqlite3.Error:
        conn.close()
        raise
    return conn


def list_staff() -> list[dict]:
    if not STAFF_DB.exists():
        return []
    with closing(_connect()) as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM staff_accounts ORDER BY rowid")]


def staff_by_username(username: str) -> sqlite3.Row | None:
    if not STAFF_DB.exists():
        return None
    with closing(_connect()) as conn:
        return conn.execute("SELECT * FROM staff_accounts WHERE username = ?", (username,)).fetchone()


def create_staff(username: str, password_hash: str, fields: dict) -> dict:
    staff_id = f"{STAFF_ID_PREFIX}{uuid4().hex}"
    with closing(_connect()) as conn, conn:
        row = conn.execute("""
            INSERT INTO staff_accounts
                (id, username, password_hash, status, name, email, role, department, contactNumber, licenseNo)
            VALUES (:id, :username, :password_hash, 'Active', :name, :email, :role, :department, :contactNumber, :licenseNo)
            RETURNING *
        """, {**fields, "id": staff_id, "username": username, "password_hash": password_hash}).fetchone()
        return dict(row)


def update_staff(staff_id: str, fields: dict) -> dict | None:
    with closing(_connect()) as conn, conn:
        row = conn.execute("""
            UPDATE staff_accounts
            SET name = :name, email = :email, role = :role, status = :status,
                department = :department, auth_version = auth_version + CASE
                    WHEN role != :role OR status != :status OR email != :email THEN 1 ELSE 0 END
            WHERE id = :id
            RETURNING *
        """, {**fields, "id": staff_id}).fetchone()
        return dict(row) if row else None


def staff_session_current(staff_id: str, role: str, auth_version: int | None) -> bool:
    if not staff_id.startswith(STAFF_ID_PREFIX):
        return True
    if not STAFF_DB.exists():
        return False
    with closing(_connect()) as conn:
        return conn.execute("""
            SELECT 1 FROM staff_accounts
            WHERE id = ? AND role = ? AND status = 'Active' AND auth_version = ?
        """, (staff_id, role, auth_version)).fetchone() is not None
