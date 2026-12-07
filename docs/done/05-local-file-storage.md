# 05 – Local file storage

**Goal:** files live on `/data/files`, S3 and boto3 gone, sandbox can't see `/data`.
**Milestone:** M2 · **Branch:** `feat/local-storage`
**Docs:** [Implementation plan, 2B](../Slim%20Fork%20–%20Implementation%20Plan.md#2b-local-file-storage) · findings F1, F7
**Blocked by:** 04

## Checklist
- [x] `src/services/storage.py`: put/get/copy_to/delete/delete_prefix/list (2.6) (3e8e0e5)
- [x] Path safety, atomic writes, `0700`/`0600` modes (2.7) (3e8e0e5)
- [x] Rewire `FileService`; delete presigned methods and bucket code (2.8) (ff7f226)
- [x] Remove remaining S3 uses, `config/s3.py`, `boto3`, state archival (2.9) (e0ad67c, ff7f226)
- [x] Cleanup task deletes expired files; start-up orphan sweep (2.10) (ff7f226)
- [x] tmpfs mask for `/data` in the executor wrapper (2.11) (daeb7b1)

## Done when
- Upload, exec and download work without Garage; isolation test passes.
