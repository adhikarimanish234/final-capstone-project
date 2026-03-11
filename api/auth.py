import base64
import hashlib
import hmac
import os
import secrets
import time

from database import (
    cleanup_expired_sessions,
    create_session,
    delete_session,
    get_master_user,
    get_session,
)


def generate_salt(length: int = 16) -> str:
    return base64.urlsafe_b64encode(os.urandom(length)).decode()


def pbkdf2_hash_password(password: str, salt_b64: str, iterations: int = 200_000) -> str:
    salt = base64.urlsafe_b64decode(salt_b64.encode())
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return base64.urlsafe_b64encode(dk).decode()


def verify_password(password: str, stored_hash: str, salt_b64: str) -> bool:
    computed = pbkdf2_hash_password(password, salt_b64)
    return hmac.compare_digest(computed, stored_hash)


def create_auth_token(ttl_hours: int = 12):
    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + (ttl_hours * 3600)
    create_session(token, expires_at)
    return token, expires_at


def validate_auth_token(token: str) -> bool:
    if not token:
        return False

    now = int(time.time())
    cleanup_expired_sessions(now)
    row = get_session(token)

    if not row:
        return False

    return row["expires_at"] >= now


def logout_token(token: str):
    delete_session(token)


def master_password_exists() -> bool:
    return get_master_user() is not None