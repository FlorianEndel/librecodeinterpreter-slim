# 07 – One-service compose and restart test

**Goal:** one container, one volume; LibreChat works, also after a restart.
**Milestone:** M2 · **Branch:** `feat/single-compose`
**Docs:** [Implementation plan, 2D](../Slim%20Fork%20–%20Implementation%20Plan.md#2d-compose-restart-test-decision)
**Blocked by:** 06

## Checklist
- [x] One-service `docker-compose.yml`, short `.env.example`, Python healthcheck (in the image) (2.17) (b2a433e, 93aed90)
- [x] `tests/functional/test_restart.py` in CI, with the whole functional suite against compose (2.18) (3fea1b1, 9375bad, 79bb9e5)
- [x] LibreChat E2E automated with `@librechat/agents`' `execute_code` tool: CSV → chart → `.xlsx` → download → follow-up (2.19) (7864828, a73bda7). A manual run in the real LibreChat UI is left for Florian.
- [x] Decide memory-only vs SQLite: memory only, see decisions.md Q13 (2.20) (3fea1b1, 62c9c5d)
- [x] Trim upstream docs, update README and CONFIGURATION (2.21) (62c9c5d)
- [x] Measure idle RAM, compare with baseline (Florian, on the homelab; numbers in baseline.md)

## Done when
- Compose has one service; E2E passes after restart; decision recorded in the project plan.
