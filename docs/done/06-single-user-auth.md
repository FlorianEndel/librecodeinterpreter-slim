# 06 – Single API key, removals

**Goal:** one API key from `.env`; admin API, dashboard, archival (and metrics per Q6) removed.
**Milestone:** M2 · **Branch:** `feat/single-user`
**Docs:** [Implementation plan, 2C](../Slim%20Fork%20–%20Implementation%20Plan.md#2c-single-user-auth-and-removals)
**Blocked by:** 05, Q6 (metrics), Q8 (HTTPS)

## Checklist
- [x] Auth: `x-api-key` and Basic against one `API_KEY`, `hmac.compare_digest`; no auto-generated or logged key (2.12) (9ace13d, aea13d8)
- [x] Remove admin API, dashboard, key manager, state archival, admin CLIs (2.13) (98edca3, 9ace13d; archival in e0ad67c)
- [x] Remove metrics service and `aiosqlite` (per Q6) (2.14) (debd82f)
- [x] Remove built-in HTTPS (per Q8) (2.15) (14b659a)
- [x] Delete dead tests, utils and scripts; keep `test_auth_basic.py`, `test_auth_disabled.py` (2.16) (93e7c33, 681a85c)
- [x] Found on the way: fallback REPL start skipped the mount wrapper (502cc53)

## Done when
- LibreChat-style Basic auth works; no admin routes left; tests green.
