# 09 – Homelab cut-over

**Goal:** homelab runs the slim image on an internal network, updated by Renovate.
**Milestone:** M4 · **Branch:** in the homelab repo, `feat/code-interpreter-slim`
**Docs:** [Project plan, homelab](../Slim%20Fork%20–%20Project%20Plan.md#homelab-deployment) · [Implementation plan, phase 4](../Slim%20Fork%20–%20Implementation%20Plan.md#phase-4--homelab-cut-over-m4-23-h-florian-on-the-homelab)
**Blocked by:** 08

## Checklist
- [x] Internal network, attach LibreChat (4.1) (homelab: `librechat_sandbox`, internal, no ports)
- [x] ~~Read-only PAT, `docker login ghcr.io`~~ not needed: the package is public (4.2)
- [x] Add the one-service compose pinned to `1.0.0`, switch `LIBRECHAT_CODE_BASEURL` (4.3); now `1.1.0` with LibreChat JWT auth (todo 10)
- [x] Privilege test: `SYS_ADMIN` + `apparmor:unconfined` are enough in an unprivileged Proxmox LXC, nothing privileged (4.4). Needed `SANDBOX_UID=60001`: UID 1001 was busy on the host (todo 11)
- [ ] Homelab Renovate automerge rule for minor/patch (no host rule needed, package is public) (4.5)
- [x] Checks: `/health`, LibreChat UI (code, upload, charts) (4.6)
- [ ] Expected: homelab Renovate bumps to `1.1.1` (prod fixes) by itself and it deploys
- [ ] Then drop `SANDBOX_UID=60001` from the homelab compose (60001 is now the default)
- [ ] Expected: homelab Renovate automerges `1.2.0` (analysis packages, minor) and it deploys
- [ ] LibreChat UI: a ggplot-style chart with plotnine from an uploaded CSV
- [ ] After a clean week (~2026-12-14): remove old services, volumes and archives (4.7, cut-over guide §11)

## Done when
- Homelab Renovate automerges a patch release and it deploys.
