# OFPHIL Sensitive Storage Git Audit

**Audit Date**: 2026-12-08  

## Tracked Sensitive Storage Finding
- `storage/documents_registry.json` is currently **tracked in Git** (recent commits: `c05b40f`, `2dd2164`, `e8d1567`).
- Contains 6 seeded records and 8 historical/runtime records.
- **No Git history rewriting was performed.**

## Proposed Safe Exclusion Plan (Awaiting Owner Approval)
1. Add the following patterns to `.gitignore`:
   - `storage/documents_registry.json`
   - `storage/documents/originals/`
   - `storage/documents/forensics/`
   - `*.enc`, `*.key`, `.env`
2. Upon explicit owner approval, untrack from future commits while preserving local data:
   ```bash
   git rm --cached storage/documents_registry.json
   ```
3. Review repository access and rotate any exposed development secrets if the repository was shared externally.
