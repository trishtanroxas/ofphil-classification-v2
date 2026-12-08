# OFPHIL Dataset Access Control Verification
**Date**: 2026-12-08
- GET /data -> **HTTP 404** (PASS: raw dataset directory is not publicly served).
- GET /api/v1/datasets -> **HTTP 200** (MINOR GAP: returns synthetic dataset metadata list without Bearer auth; recommended to gate behind require_roles).
- Local filesystem access is governed by Windows NTFS user-scoped ACLs.
