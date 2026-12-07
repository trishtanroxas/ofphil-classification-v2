# Repository Rollback Guide

All relocations were performed via `git mv` and recorded in `FILE_PATH_MIGRATION_MAP.csv`.

To revert the cleanup commit safely without losing history:
```bash
git revert HEAD
```
