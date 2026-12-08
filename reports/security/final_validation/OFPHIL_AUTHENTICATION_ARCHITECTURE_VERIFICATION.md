# OFPHIL Authentication Architecture Verification

**Audit Date**: 2026-12-08  
**Verified Source**: `backend/app/core/security.py`, `backend/app/core/rbac.py`

## 1. Exact Implemented Mechanism
- **Token Format**: `itsdangerous.URLSafeTimedSerializer` signed tokens (**NOT JWT**).
- **Signing Mechanism**: HMAC-SHA512 via `URLSafeTimedSerializer(secret_key=AUTH_SECRET_KEY|SECRET_KEY, salt="ofphil-auth-token-v1")`.
- **Expiration Enforcement**: Timestamp-checked via `serializer.loads(token, max_age=86400)` raising `SignatureExpired` (HTTP 401).
- **Tamper Verification**: Cryptographic signature check raising `BadSignature` (HTTP 401).
- **Password Hashing**: **Argon2id** (`argon2.PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4, hash_len=32, salt_len=16)`).
- **Role Claim Handling & Authorization**: `get_current_authenticated_user` and `require_roles` extract verified `sub` and `role` from the Bearer token, ignoring client-spoofable `x-user-role` headers.

## 2. Manuscript Correction Notice (Table 4.22)
- Table 4.22 should be updated from "JWT verification" to **"Cryptographically Signed Timed Bearer Tokens (`URLSafeTimedSerializer`) and Argon2id Password Hashing"** to accurately reflect the verified implementation without silently replacing the working authentication architecture.
