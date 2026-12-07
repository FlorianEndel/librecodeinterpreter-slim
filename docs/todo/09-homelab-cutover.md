# 09 – Homelab cut-over

**Goal:** homelab runs the slim image on an internal network, updated by Renovate.
**Milestone:** M4 · **Branch:** in the homelab repo, `feat/code-interpreter-slim`
**Docs:** [Project plan, homelab](../Slim%20Fork%20–%20Project%20Plan.md#homelab-deployment) · [Implementation plan, phase 4](../Slim%20Fork%20–%20Implementation%20Plan.md#phase-4--homelab-cut-over-m4-23-h-florian-on-the-homelab)
**Blocked by:** 08

## Checklist
- [ ] `docker network create --internal librechat-code`, attach LibreChat (4.1)
- [ ] Read-only PAT, `docker login ghcr.io` (4.2)
- [ ] Add the one-service compose pinned to `1.0.0`, switch `LIBRECHAT_CODE_BASEURL` (4.3)
- [ ] Privilege test: `SYS_ADMIN` + `apparmor:unconfined`, else `privileged`; record result (4.4)
- [ ] Homelab Renovate host rule + automerge rule (4.5)
- [ ] Checks: `/health`, E2E, restart, no outbound access (4.6)
- [ ] After a clean week: remove old services and volumes (4.7)

## Done when
- Homelab Renovate automerges a patch release and it deploys.
