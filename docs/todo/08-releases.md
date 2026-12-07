# 08 – Releases and weekly rebuild

**Goal:** SemVer releases to GHCR from Conventional Commits, weekly base refresh.
**Milestone:** M3 · **Branch:** `ci/releases`
**Docs:** [Project plan, release.yml](../Slim%20Fork%20–%20Project%20Plan.md#releaseyml-versions-and-publishing) · [Implementation plan, phase 3](../Slim%20Fork%20–%20Implementation%20Plan.md#phase-3--releases-m3-24-h)
**Blocked by:** 07, Q10 (amd64 only)

## Checklist
- [ ] `scripts/next_version.py` (short, stdlib only) + unit test (3.1)
- [ ] `release.yml`: push, weekly cron, dispatch; `concurrency: release` (3.2)
- [ ] Push flow: version → tests → build → Trivy → GHCR tags → GitHub Release + SBOM (3.3)
- [ ] Weekly flow: `--pull --no-cache`, SBOM package diff, patch only if changed (3.4)
- [ ] Permissions: default read, release job write (3.5)
- [ ] Tag `1.0.0` by hand; verify one weekly run (3.7)

## Done when
- A push produces a release; a weekly run with base changes produces a patch, without changes nothing.
