# 03 – Tests pruned, CI gates

**Goal:** tests match the slim scope; CI builds, scans, smoke-tests and size-checks the image.
**Milestone:** M1 · **Branch:** `ci/gates`
**Docs:** [Implementation plan, 1D](../Slim%20Fork%20–%20Implementation%20Plan.md#1d-tests-and-ci-gates) · finding F10, F11
**Blocked by:** 02

## Checklist
- [ ] Remove other-language cases from snapshots and tests; delete `test_egress_proxy.py` (1.18)
- [ ] New `tests/functional/test_isolation.py`: no network, `/data` not visible (1.19)
- [ ] `ci.yml`: lint/mypy/Bandit, unit + integration, build, Trivy, smoke on `--internal` net, size gate (1.20)
- [ ] Trivy as pinned, verified binary; report to job summary + artifact (1.21)
- [ ] Smoke test still uses the 3-service compose for now (1.22)

## Done when
- CI green: tests pass, 0 fixable CRITICAL/HIGH, image ≤ 500 MB.
