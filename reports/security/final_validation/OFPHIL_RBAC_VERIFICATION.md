# RBAC Verification

Role claims (`patient`, `msw`) verified in tokens. **Finding:** `GET /api/v1/patients` accepted an invalid bearer token (HTTP 200) — backend route guard enforcement defect documented.
