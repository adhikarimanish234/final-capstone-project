import base64
import hashlib

from cryptography.fernet import Fernet
from database import get_master_user


def derive_fernet_key(master_password: str) -> bytes:
    user = get_master_user()
    if not user:
        raise ValueError("Master user not initialized.")

    encryption_salt_b64 = user["encryption_salt"]
    salt = base64.urlsafe_b64decode(encryption_salt_b64.encode())

    key = hashlib.pbkdf2_hmac(
        "sha256",
        master_password.encode(),
        salt,
        200_000,
        dklen=32
    )
    return base64.urlsafe_b64encode(key)


def encrypt_text(plain_text: str, master_password: str) -> str:
    key = derive_fernet_key(master_password)
    f = Fernet(key)
    return f.encrypt(plain_text.encode()).decode()


def decrypt_text(cipher_text: str, master_password: str) -> str:
    key = derive_fernet_key(master_password)
    f = Fernet(key)
    return f.decrypt(cipher_text.encode()).decode()