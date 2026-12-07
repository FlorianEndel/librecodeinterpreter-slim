# 06 – Single API key, removals

**Goal:** one API key from `.env`; admin API, dashboard, archival (and metrics per Q6) removed.
**Milestone:** M2 · **Branch:** `feat/single-user`
**Docs:** [Implementation plan, 2C](../Slim%20Fork%20–%20Implementation%20Plan.md#2c-single-user-auth-and-removals)
**Blocked by:** 05, Q6 (metrics), Q8 (HTTPS)

## Checklist
- [ ] Auth: `x-api-key` and Basic against one `API_KEY`, `hmac.compare_digest` (2.12)
- [ ] Remove admin API, dashboard, key manager, state archival, admin CLIs (2.13)
- [ ] Remove metrics service and `aiosqlite` (per Q6) (2.14)
- [ ] Remove built-in HTTPS (per Q8) (2.15)
- [ ] Delete dead tests; keep `test_auth_basic.py`, `test_auth_disabled.py` (2.16)

## Done when
- LibreChat-style Basic auth works; no admin routes left; tests green.
