# 11 – Fixes from the homelab run

**Goal:** the findings from the first production run (2026-12-07) are fixed, so the next deployment needs no workarounds.
**Branch:** `fix/prod-feedback`
**Docs:** [CONFIGURATION](../CONFIGURATION.md) · [DEPLOYMENT](../DEPLOYMENT.md) · [SECURITY](../SECURITY.md) · [todo 09](09-homelab-cutover.md)
**Blocked by:** none

## Checklist
- [x] Sandbox UID default `60001` instead of `1001`: nsjail's `--rlimit_nproc` counts all processes of that UID on the host, and 1001 is a common host user (homelab: 429 threads, every run failed with "Cannot fork") (26abe7f)
- [x] `/health` returns 503 when the warm-up keeps failing to start a sandbox, so Docker marks the container unhealthy (1f00cc7)
- [x] No "sandbox_pool health check failed" / "degraded" warning while the pool is still warming up (1f00cc7)
- [x] Logs, `/health` and OpenAPI report the image version (`APP_VERSION`, set at build) and the name `librecodeinterpreter-slim` (9041ec8, 1f00cc7)
- [x] Docs: JWT mode is required for LibreChat ≥ 0.8.8; sandbox UID note in DEPLOYMENT and SECURITY (d5dcf97)
- [ ] Expected: the homelab runs the `1.1.1` release without `SANDBOX_UID` set (tracked in todo 09)

## Done when
- CI is green; a release is published; the homelab runs it without `SANDBOX_UID` set.
