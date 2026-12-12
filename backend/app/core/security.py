"""
Security utilities and cryptographic services for OFPHIL Classification V2:
- Password hashing with Argon2id
- Application-level field encryption via AES-256-GCM (cryptography.hazmat)
- Secure token generation
- Data masking for PII/PHI
"""
import base64
import os
import secrets
from typing import Optional, Tuple, Dict, Any
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

# Initialize Argon2id password hasher with secure memory & time cost parameters
_ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,  # 64 MiB
    parallelism=4,
    hash_len=32,
    salt_len=16
)


def hash_password(password: str) -> str:
    """Hashes a plaintext password using Argon2id."""
    return _ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against an Argon2id hash."""
    try:
        return _ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, Exception):
        return False


def needs_rehash(hashed_password: str) -> bool:
    """Checks whether the password hash requires upgrading to newer parameters."""
    return _ph.check_needs_rehash(hashed_password)


def generate_token(length: int = 32) -> str:
    """Generate a cryptographically secure URL-safe random string."""
    return secrets.token_urlsafe(length)


def mask_sensitive_string(val: Optional[str]) -> str:
    """Mask credentials, tokens, or PII for safe display without information leakage."""
    if not val:
        return "Not Set"
    if len(val) <= 6:
        return "******"
    return f"{val[:3]}...{val[-3:]}"


def mask_patient_identifier(val: Optional[str]) -> str:
    """Mask patient full names or IDs for logs and non-clinical displays."""
    if not val:
        return "[ANONYMIZED]"
    parts = val.split()
    if len(parts) == 1:
        return f"{parts[0][0]}***"
    return f"{parts[0][0]}*** {parts[-1][0]}***"


# -----------------------------------------------------------------------------
# AES-256-GCM Encryption Services for Sensitive Field & File Protection
# -----------------------------------------------------------------------------
def derive_or_validate_key(key: bytes) -> bytes:
    """Ensures encryption key is exactly 256 bits (32 bytes)."""
    if len(key) != 32:
        raise ValueError("Encryption key must be exactly 32 bytes (256 bits) for AES-256-GCM.")
    return key


def encrypt_data(plaintext: bytes, key: bytes, associated_data: Optional[bytes] = None) -> bytes:
    """
    Encrypts arbitrary data using AES-256-GCM.
    Returns: 12-byte IV + ciphertext with 16-byte authentication tag appended.
    """
    aesgcm = AESGCM(derive_or_validate_key(key))
    iv = os.urandom(12)  # Standard 96-bit nonce
    ciphertext = aesgcm.encrypt(iv, plaintext, associated_data)
    return iv + ciphertext


def decrypt_data(encrypted_payload: bytes, key: bytes, associated_data: Optional[bytes] = None) -> bytes:
    """
    Decrypts AES-256-GCM payload.
    Extracts 12-byte IV and verifies GCM authentication tag.
    """
    if len(encrypted_payload) < 28:
        raise ValueError("Invalid encrypted payload size.")
    aesgcm = AESGCM(derive_or_validate_key(key))
    iv = encrypted_payload[:12]
    ciphertext = encrypted_payload[12:]
    return aesgcm.decrypt(iv, ciphertext, associated_data)


# -----------------------------------------------------------------------------
# Signed Session / Access Token Utilities (itsdangerous URLSafeTimedSerializer)
# -----------------------------------------------------------------------------
_RUNTIME_FALLBACK_SECRET = secrets.token_urlsafe(32)


def _load_secret_from_dotenv() -> Optional[str]:
    """Load AUTH_SECRET_KEY or SECRET_KEY from project root .env if not exported to os.environ."""
    from pathlib import Path
    env_path = Path(__file__).resolve().parents[3] / ".env"
    if not env_path.is_file():
        return None
    try:
        found: Dict[str, str] = {}
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            k = k.strip()
            if k in ("AUTH_SECRET_KEY", "SECRET_KEY"):
                found[k] = v.strip().strip('"').strip("'")
        return found.get("AUTH_SECRET_KEY") or found.get("SECRET_KEY")
    except Exception:
        return None


def _get_token_serializer() -> URLSafeTimedSerializer:
    secret = (
        os.environ.get("AUTH_SECRET_KEY")
        or os.environ.get("SECRET_KEY")
        or _load_secret_from_dotenv()
        or _RUNTIME_FALLBACK_SECRET
    )
    return URLSafeTimedSerializer(secret_key=secret, salt="ofphil-auth-token-v1")


def create_access_token(sub: str, role: str, *, auth_version: int | None = None) -> str:
    """Create a cryptographically signed access token with subject and role."""
    serializer = _get_token_serializer()
    claims = {"sub": sub, "role": role.strip().lower()}
    if auth_version is not None:
        claims["auth_version"] = auth_version
    return serializer.dumps(claims)


def verify_access_token(token: str, max_age: int = 86400) -> Dict[str, Any]:
    """
    Verify a signed access token's signature and expiration.
    Raises SignatureExpired or BadSignature on failure.
    """
    serializer = _get_token_serializer()
    claims = serializer.loads(token, max_age=max_age)
    from app.services.staff_service import staff_session_current

    if not staff_session_current(str(claims.get("sub", "")), claims.get("role"), claims.get("auth_version")):
        raise BadSignature("Staff authorization is no longer current.")
    return claims
