# Authentication & Authorization Verification

Password hashing, token signing, and tampered-token rejection PASSED. **Finding:** `backend/app/core/security.py` uses `itsdangerous.URLSafeTimedSerializer` rather than JWT, and `GET /api/v1/patients` currently returns HTTP 200 without authentication (flagged defect).
