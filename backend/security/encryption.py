"""
AES-256-GCM Authenticated Encryption at Rest for OFPHIL Pipeline 1.
Never hardcodes encryption keys; reads base64-encoded 32-byte key from OFPHIL_ENCRYPTION_KEY_B64.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12  # 96-bit standard GCM nonce
KEY_SIZE = 32    # 256-bit AES key
ENV_KEY_VAR = "OFPHIL_ENCRYPTION_KEY_B64"


def generate_key_b64() -> str:
    """Generate a cryptographically secure 256-bit key encoded as base64."""
    return base64.urlsafe_b64encode(AESGCM.generate_key(bit_length=256)).decode("ascii")


def load_key_from_env(env_var: str = ENV_KEY_VAR) -> bytes:
    raw = os.environ.get(env_var, "").strip()
    if not raw:
        raise RuntimeError(f"Encryption key not set in environment variable '{env_var}'.")
    key = base64.urlsafe_b64decode(raw.encode("ascii"))
    if len(key) != KEY_SIZE:
        raise ValueError(f"Invalid AES-256 key length: expected {KEY_SIZE} bytes, got {len(key)}.")
    return key


def encrypt_bytes(plaintext: bytes, key: Optional[bytes] = None, aad: Optional[bytes] = None) -> bytes:
    k = key if key is not None else load_key_from_env()
    nonce = os.urandom(NONCE_SIZE)
    ct = AESGCM(k).encrypt(nonce, plaintext, aad)
    return nonce + ct


def decrypt_bytes(blob: bytes, key: Optional[bytes] = None, aad: Optional[bytes] = None) -> bytes:
    if len(blob) <= NONCE_SIZE:
        raise ValueError("Encrypted payload is truncated or invalid.")
    k = key if key is not None else load_key_from_env()
    nonce, ct = blob[:NONCE_SIZE], blob[NONCE_SIZE:]
    return AESGCM(k).decrypt(nonce, ct, aad)


def encrypt_file(src: Path, dst: Path, key: Optional[bytes] = None) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(encrypt_bytes(src.read_bytes(), key=key))
    return dst


def decrypt_file(src: Path, dst: Path, key: Optional[bytes] = None) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(decrypt_bytes(src.read_bytes(), key=key))
    return dst
