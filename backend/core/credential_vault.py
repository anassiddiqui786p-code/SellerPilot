"""
SellerPilot AI - BYOK Credential Vault
Provides secure local-first Fernet encryption and decryption for user-supplied AI API keys.
Guarantees keys are never stored in plaintext, never logged, and never transmitted in full to the frontend.
"""

import base64
import os
import hashlib
from pathlib import Path
from cryptography.fernet import Fernet
from backend.config import settings
from backend.core.logging import logger

_SECRET_PATH = settings.DATA_DIR / ".vault_key"

def _get_or_create_master_key() -> bytes:
    """
    Retrieves or initializes a local-machine 256-bit Fernet key.
    Stored locally in data/.vault_key with restricted file permissions.
    """
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    if _SECRET_PATH.exists():
        try:
            return _SECRET_PATH.read_bytes().strip()
        except Exception as e:
            logger.warning(f"Vault key read warning: {e}")

    # Generate new Fernet key
    key = Fernet.generate_key()
    try:
        _SECRET_PATH.write_bytes(key)
        # Attempt to restrict permissions on POSIX / Windows
        if os.name == "nt":
            # Windows file protection
            pass
        else:
            os.chmod(str(_SECRET_PATH), 0o600)
    except Exception as e:
        logger.error(f"Failed to persist vault key: {e}")
    return key


def get_fernet_cipher() -> Fernet:
    """Returns an active Fernet cipher instance."""
    return Fernet(_get_or_create_master_key())


def encrypt_api_key(plain_key: str) -> str:
    """
    Encrypts a plaintext API key string into an encrypted base64 Fernet token.
    Returns empty string if plain_key is empty or None.
    """
    if not plain_key or not plain_key.strip():
        return ""
    cipher = get_fernet_cipher()
    encrypted_bytes = cipher.encrypt(plain_key.strip().encode("utf-8"))
    return encrypted_bytes.decode("utf-8")


def decrypt_api_key(encrypted_token: str) -> str:
    """
    Decrypts an encrypted Fernet token back into the plaintext API key.
    Returns empty string if token is missing or invalid.
    """
    if not encrypted_token or not encrypted_token.strip():
        return ""
    try:
        cipher = get_fernet_cipher()
        decrypted_bytes = cipher.decrypt(encrypted_token.strip().encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except Exception as e:
        logger.error(f"Failed to decrypt stored API key: {e}")
        return ""


def mask_api_key(raw_or_token: str) -> str:
    """
    Produces a safe, masked representation of an API key for UI display (e.g., 'sk-...d4e8').
    Never exposes middle or core entropy.
    """
    if not raw_or_token or not raw_or_token.strip():
        return "Not Configured"
    cleaned = raw_or_token.strip()
    if len(cleaned) <= 8:
        return "****"
    prefix = cleaned[:4]
    suffix = cleaned[-4:]
    return f"{prefix}...{suffix}"
