# 00 – Repo, baseline and Renovate

**Goal:** private repo that mirrors upstream, Renovate onboarded, minimal CI, baseline numbers recorded.
**Milestone:** M0 · **Branch:** `chore/repo-setup` (the initial import is the only direct push to `main`)
**Docs:** [Project plan](../Slim%20Fork%20–%20Project%20Plan.md#repo-setup) · [Implementation plan, phase 0](../Slim%20Fork%20–%20Implementation%20Plan.md#phase-0--repo-baseline-and-automation-skeleton-m0-23-h)
**Blocked by:** Q1 (GitHub owner), Q2 (this folder becomes the repo), Q9 (who measures the baseline)

## Checklist
- [ ] Create private repo `librecodeinterpreter-slim` on GitHub (0.1)
- [ ] Clone upstream into this folder, keep history, add `upstream` remote, push `main` (0.2)
- [ ] README: upstream start SHA and "Changes from upstream" section (0.3, 0.4)
- [ ] Remove `.github/dependabot.yml`, add `renovate.json` from the project plan (0.5)
- [ ] Install Renovate app on this repo, merge onboarding PR (0.5)
- [ ] Minimal `ci.yml`: lint + unit tests, actions pinned by SHA, `contents: read` (0.6)
- [ ] Repo settings: squash merge only, delete head branches (0.7)
- [ ] Measure baseline on the homelab: image size, idle RAM, Trivy counts → `docs/baseline.md` (0.8)

## Done when
- Renovate's first PRs exist and CI runs green on a PR.
- `docs/baseline.md` has size, RAM and CVE numbers.
