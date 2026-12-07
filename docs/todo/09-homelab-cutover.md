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
- [ ] Homelab Renovate host rule + automerge rule (4.5)
- [x] Checks: `/health`, LibreChat UI (code, upload, charts) (4.6)
- [ ] After a clean week: remove old services and volumes (4.7)

## Done when
- Homelab Renovate automerges a patch release and it deploys.
