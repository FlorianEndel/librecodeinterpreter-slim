# Baseline: upstream vs slim

Measured with `.github/workflows/scan-image.yml` and the CI image job on 2026-12-07 (linux/amd64, Trivy v0.36.0 action).

| | Upstream `ghcr.io/usnavy13/librecodeinterpreter:main` | Slim (CI build) |
| --- | --- | --- |
| Uncompressed image size | 2132 MB | about 130 MB |
| CRITICAL / HIGH, all | 172 / 2394 | not gated |
| CRITICAL / HIGH, fixable | 142 / 2014 | 0 / 0 (CI fails otherwise) |
| Containers | 3 (API, Redis, Garage) | 1 |
| Idle RAM | to measure on the homelab | to measure on the homelab |
