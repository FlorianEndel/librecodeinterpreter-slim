# 01 – Slim multi-stage image

**Goal:** Dockerfile rebuilt on `python:3.15-slim-trixie` with three stages and split requirements.
**Milestone:** M1 · **Branch:** `build/slim-image`
**Docs:** [Implementation plan, 1A–1B](../Slim%20Fork%20–%20Implementation%20Plan.md#1a-dependencies) · findings F2, F5, F8, F9
**Blocked by:** Q3 (one or two venvs), Q4 (cloudpickle + lz4)

## Checklist
- [x] Split `requirements.txt` (runtime) and `requirements-dev.txt`; drop `requests`, `locust` (1.1) (a51a9d5)
- [x] Add `docker/requirements/sandbox.txt`, delete other `docker/requirements/*` (1.2) (a51a9d5)
- [x] Check cp315 wheels exist for all pins; lz4 had none, replaced by stdlib zstd (1.3) (a51a9d5, b80f37a)
- [x] Stage `nsjail-build` with pinned `NSJAIL_REF` (1.4) (6b3a8d4)
- [x] Stage `venv`: app venv (+ sandbox venv per Q3), `--only-binary=:all:` (1.5) (6b3a8d4)
- [x] Runtime stage: nsjail libs from `ldd`, confirm `unshare`/`mount` present (1.6) (6b3a8d4, 278268b)
- [x] Remove pip/setuptools/wheel, strip setuid/setgid (1.7) (6b3a8d4)
- [x] Users and dirs: `codeuser`, `SANDBOX_UID`, `/data` root `0700` (1.8) (6b3a8d4)
- [x] OCI labels, `.dockerignore` (1.10, 1.11) (6b3a8d4, b7dc032)
- [x] Record image size in the PR description: about 130 MB (PR #10)

## Done when
- Image builds locally, ≤ 500 MB, nsjail starts.
