# 08 – Releases and weekly rebuild

**Goal:** SemVer releases to GHCR from Conventional Commits, weekly base refresh.
**Milestone:** M3 · **Branch:** `ci/releases`
**Docs:** [Project plan, release.yml](../Slim%20Fork%20–%20Project%20Plan.md#releaseyml-versions-and-publishing) · [Implementation plan, phase 3](../Slim%20Fork%20–%20Implementation%20Plan.md#phase-3--releases-m3-24-h)
**Blocked by:** 07, Q10 (amd64 only)

## Checklist
- [x] `scripts/next_version.py` (short, stdlib only) + unit test (3.1) (152483a)
- [x] `release.yml`: push, weekly cron, dispatch; `concurrency: release` (3.2) (e8b33bf)
- [x] Push flow: version → tests → build → sandbox check → Trivy → GHCR tags with SBOM and provenance → GitHub Release (3.3) (e8b33bf)
- [x] Weekly flow: `--pull --no-cache`, package-list diff (Trivy, attached as `packages.txt`), patch only if changed (3.4) (e8b33bf)
- [x] Permissions: default read, release job write (3.5) (e8b33bf)
- [x] First release [`1.0.0`](https://github.com/FlorianEndel/librecodeinterpreter-slim/releases/tag/1.0.0) published automatically on merge; a manual weekly run with an unchanged image published nothing (3.7)

## Done when
- A push produces a release; a weekly run with base changes produces a patch, without changes nothing.
