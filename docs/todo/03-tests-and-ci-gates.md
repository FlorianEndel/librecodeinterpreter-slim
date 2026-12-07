# 03 – Tests pruned, CI gates

**Goal:** tests match the slim scope; CI builds, scans, smoke-tests and size-checks the image.
**Milestone:** M1 · **Branch:** `ci/gates`
**Docs:** [Implementation plan, 1D](../Slim%20Fork%20–%20Implementation%20Plan.md#1d-tests-and-ci-gates) · finding F10, F11
**Blocked by:** 02

## Checklist
- [x] Remove other-language cases from snapshots and tests; delete `test_egress_proxy.py` (1.18) (bb737f7, cca901b)
- [x] New `tests/functional/test_isolation.py`: no network, `/data` not visible (1.19) (128d979)
- [x] `ci.yml`: lint/mypy/Bandit, unit + integration, build, Trivy, sandbox smoke, size gate (1.20) (16618dd, 73f613e)
- [x] Trivy pinned by action SHA (v0.36.0, after GHSA-69fq-xp46-6x23); report in log and job summary (1.21) (16618dd, 1402ec1)
- [x] Smoke test: superseded by the functional suite against the one-service compose (1.22) (9375bad)

## Done when
- CI green: tests pass, 0 fixable CRITICAL/HIGH, image ≤ 500 MB.
