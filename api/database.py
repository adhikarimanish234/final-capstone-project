import os
import sqlite3
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "vault.db")


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS master_user (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            encryption_salt TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS passwords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            website TEXT NOT NULL,
            username TEXT NOT NULL,
            password_encrypted TEXT NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(website, username)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT NOT NULL UNIQUE,
            expires_at INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)


def get_master_user():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM master_user WHERE id = 1")
        return cursor.fetchone()


def set_master_user(password_hash: str, password_salt: str, encryption_salt: str):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM master_user WHERE id = 1")
        existing = cursor.fetchone()

        if existing:
            raise ValueError("Master password already set.")

        cursor.execute("""
            INSERT INTO master_user (id, password_hash, password_salt, encryption_salt)
            VALUES (1, ?, ?, ?)
        """, (password_hash, password_salt, encryption_salt))


def upsert_password(website: str, username: str, password_encrypted: str, notes: str = ""):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO passwords (website, username, password_encrypted, notes)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(website, username)
            DO UPDATE SET
                password_encrypted=excluded.password_encrypted,
                notes=excluded.notes,
                updated_at=CURRENT_TIMESTAMP
        """, (website, username, password_encrypted, notes))


def get_password(website: str):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM passwords
            WHERE website = ?
            ORDER BY updated_at DESC
        """, (website,))
        return cursor.fetchall()


def list_passwords():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, website, username, notes, created_at, updated_at
            FROM passwords
            ORDER BY website ASC, username ASC
        """)
        return cursor.fetchall()


def delete_password(website: str, username: str):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM passwords
            WHERE website = ? AND username = ?
        """, (website, username))
        return cursor.rowcount


def create_session(token: str, expires_at: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sessions (token, expires_at)
            VALUES (?, ?)
        """, (token, expires_at))


def get_session(token: str):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE token = ?", (token,))
        return cursor.fetchone()


def delete_session(token: str):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sessions WHERE token = ?", (token,))


def cleanup_expired_sessions(current_ts: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sessions WHERE expires_at < ?", (current_ts,))