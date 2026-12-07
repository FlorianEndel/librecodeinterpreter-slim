# 07 – One-service compose and restart test

**Goal:** one container, one volume; LibreChat works, also after a restart.
**Milestone:** M2 · **Branch:** `feat/single-compose`
**Docs:** [Implementation plan, 2D](../Slim%20Fork%20–%20Implementation%20Plan.md#2d-compose-restart-test-decision)
**Blocked by:** 06

## Checklist
- [ ] One-service `docker-compose.yml`, short `.env.example`, Python healthcheck (2.17)
- [ ] `tests/functional/test_restart.py` in CI (2.18)
- [ ] Manual LibreChat E2E: CSV → chart → `.xlsx`, then restart, then follow-up (2.19)
- [ ] Decide memory-only vs SQLite; add `sqlite_state.py` only if needed (2.20)
- [ ] Trim upstream docs, update README and CONFIGURATION (2.21)
- [ ] Measure idle RAM, compare with baseline

## Done when
- Compose has one service; E2E passes after restart; decision recorded in the project plan.
