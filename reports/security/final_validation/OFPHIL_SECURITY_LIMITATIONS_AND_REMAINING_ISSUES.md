# Security Limitations & Remaining Issues

1. `GET /api/v1/patients` lacks mandatory auth/RBAC dependency in dev mode (`AUTH-04` & `RBAC-02` FAILED).
2. Token implementation uses `itsdangerous.URLSafeTimedSerializer` rather than standard JWT (manuscript Table 4.22 wording should align).
3. Passing technical security tests does not constitute legal/regulatory compliance.
