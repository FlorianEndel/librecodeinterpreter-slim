# Baseline: upstream vs slim

Measured with `.github/workflows/scan-image.yml` and the CI image job on 2026-12-07 (linux/amd64, Trivy v0.36.0 action).

| | Upstream `ghcr.io/usnavy13/librecodeinterpreter:main` | Slim (CI build) |
| --- | --- | --- |
| Image size (`docker image inspect`, CI) | 2132 MB | 124 MB; 293 MB with the analysis packages (todo 12) |
| CRITICAL / HIGH, all | 172 / 2394 | not gated |
| CRITICAL / HIGH, fixable | 142 / 2014 | 0 / 0 (CI fails otherwise) |
| Containers | 3 (API, Redis, Garage) | 1 |
| Idle RAM (homelab) | 101 MiB: API 81 + Redis 6 + Garage 14 (REPL and pool off) | 173 MiB, peak 248 MiB: API 86 + warm Python REPL 88 |
| Disk (homelab, `docker images`) | about 6.2 GB (API 6.03 GB, Redis 135 MB, Garage 71 MB) | 385 MB |

Homelab numbers from `docker stats` on 2026-12-07 (slim 1.1.0, a few minutes after start; upstream after about 5 h idle). Not like for like: upstream ran without the warm REPL. Without it the slim API needs about what upstream's API did, and Redis and Garage are gone; the extra RAM buys faster Python runs (`SANDBOX_POOL_PY=0` turns it off).
