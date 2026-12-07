# 04 – In-process state backend

**Goal:** no Redis server needed; all modules share one in-process store.
**Milestone:** M2 · **Branch:** `refactor/state-backend`
**Docs:** [Implementation plan, 2A](../Slim%20Fork%20–%20Implementation%20Plan.md#2a-state-backend) · findings F3, F4
**Blocked by:** 03, Q7 (keep `REDIS_URL` escape hatch)

## Checklist
- [x] State backend in `src/core/pool.py`: real Redis if `REDIS_URL`, else fakeredis on one shared `FakeServer` (2.1) (c98335f, 55705ff)
- [x] Route all client creation through it (pool, file, session, auth, state, health, config_validator) (2.2) (55705ff)
- [x] `get_redis_url()` returns `None` when unset; trim Redis settings (2.3) (55705ff)
- [x] Health reports `backend: memory` (2.4) (55705ff)
- [x] Tests run on the fake backend; sharing test, upload-then-list covered by the functional suite (2.5) (1e2bfca, 9375bad)

## Done when
- API runs with no Redis container; uploaded files stay listed across requests.
