# 00 – Repo, baseline and Renovate

**Goal:** private repo that mirrors upstream, Renovate onboarded, minimal CI, baseline numbers recorded.
**Milestone:** M0 · **Branch:** `chore/repo-setup` (the initial import is the only direct push to `main`)
**Docs:** [Project plan](../Slim%20Fork%20–%20Project%20Plan.md#repo-setup) · [Implementation plan, phase 0](../Slim%20Fork%20–%20Implementation%20Plan.md#phase-0--repo-baseline-and-automation-skeleton-m0-23-h)
**Decisions:** Q1, Q2, Q9 in [decisions](../decisions.md)

## Checklist
- [x] Create private repo `librecodeinterpreter-slim` on GitHub (0.1, by Florian)
- [x] Push upstream history plus docs to `main`, `upstream` remote kept (0.2) (0a8a5ae)
- [x] README: upstream start SHA and "Changes from upstream" section (0.3, 0.4) (3c880e6)
- [x] Remove `.github/dependabot.yml`, add `renovate.json` from the project plan (0.5) (9c44da2, d344f05)
- [x] Remove upstream's release workflow, which publishes to upstream's GHCR (8f597b9)
- [x] Renovate: self-hosted via `.github/workflows/renovate.yml` instead of the Mend app; Florian adds the `RENOVATE_TOKEN` secret (0.5) (PR #20, #21; secret by Florian)
- [x] Minimal `ci.yml`: lint + unit tests, actions pinned by SHA, `contents: read` (0.6) (e9a1898)
- [x] Repo settings: merge commits only, delete head branches (0.7) — set by Florian, plus a ruleset on `main`
- [x] Baseline: image size and Trivy counts of the upstream image → `docs/baseline.md` (0.8) (77a3f5b)
- [x] Baseline: idle RAM on the homelab — in `docs/baseline.md`

## Done when
- Renovate's first PRs exist and CI runs green on a PR.
- `docs/baseline.md` has size, RAM and CVE numbers.
