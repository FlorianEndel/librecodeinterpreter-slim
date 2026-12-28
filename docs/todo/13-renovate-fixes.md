# 13 – Renovate opens PRs again

**Goal:** the weekly Renovate run opens its PRs and refreshes the Dependency Dashboard (#20), which has not changed since 2026-12-07.
**Branch:** `ci/renovate-fixes`
**Docs:** [Renovate: fine-grained token permissions](https://docs.renovatebot.com/modules/platform/github/#running-using-a-fine-grained-token)
**Blocked by:** Florian adds the token permission

## Checklist
- [x] No `schedule` in `renovate.json`: GitHub starts the cron hours late, outside the old window (3f74e29)
- [x] Renovate ignores the repo's own image in `docker-compose.yml` (3f74e29)
- [x] Workflow comment lists the Commit statuses permission (e9d4f45)
- [ ] Florian: add **Commit statuses: Read and write** to the `RENOVATE_TOKEN` PAT
- [ ] Run the Renovate workflow by hand

## Done when
- The dashboard is up to date and Renovate has opened its first PRs.
