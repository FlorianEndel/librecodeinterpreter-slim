# 05 – Local file storage

**Goal:** files live on `/data/files`, S3 and boto3 gone, sandbox can't see `/data`.
**Milestone:** M2 · **Branch:** `feat/local-storage`
**Docs:** [Implementation plan, 2B](../Slim%20Fork%20–%20Implementation%20Plan.md#2b-local-file-storage) · findings F1, F7
**Blocked by:** 04

## Checklist
- [ ] `src/services/storage/local.py`: put/get/copy_to_path/delete/delete_prefix/exists (2.6)
- [ ] Path safety, atomic writes, `0700`/`0600` modes (2.7)
- [ ] Rewire `FileService`; delete presigned methods and bucket code (2.8)
- [ ] Remove remaining S3 uses, `config/s3.py`, `boto3` (2.9)
- [ ] Cleanup task deletes expired files; start-up orphan sweep (2.10)
- [ ] tmpfs mask for `/data` in the executor wrapper (2.11)

## Done when
- Upload, exec and download work without Garage; isolation test passes.
