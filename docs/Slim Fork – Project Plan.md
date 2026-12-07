# &#32;Slim Fork – Project Plan

Dec 7, 2026 · @Florian Endel

## Summary

`librecodeinterpreter-slim` is a drop-in replacement for [usnavy13/LibreCodeInterpreter](https://github.com/usnavy13/LibreCodeInterpreter). It keeps the same LibreChat Code API but runs as one container: no Redis, no S3 and no network inside the sandbox. It starts as a private GitHub repo. Renovate keeps it current, GitHub Actions publishes semantically versioned images to GHCR, and the homelab's own Renovate picks up each new version.

- **One service:** a `docker compose` file with one container and one volume, instead of API, Redis and Garage.
- **Small:** Python 3.15 on Debian 13 (trixie) slim, starting with four Python packages. The target is 500 MB or less (an estimate; upstream is 6 GB).
- **Locked down:** no fixable CRITICAL or HIGH CVEs at publish, no network inside the sandbox and no outbound traffic from the container.
- **Hands-off:** every update merges on its own once CI passes, except a short list that needs a person.
- **Cost:** free on GitHub Free as a private repo, within three limits: no branch protection, no Security tab, and 2,000 Actions minutes a month.
- **Effort:** roughly 3–5 days to set up, most of it the single-container work, then about 15 minutes a week.

## Decisions

These were decided on 7 December 2026 and shape every section below.

| Topic | Decision | What follows from it |
| --- | --- | --- |
| Repo visibility | Private to start; public later if it works well | 2,000 Actions minutes a month, no branch protection, no Security tab, no artifact attestations; the homelab needs a read-only token to pull |
| Name | `librecodeinterpreter-slim` for the repo and the image | `ghcr.io/<owner>/librecodeinterpreter-slim` |
| Scope | A very simple drop-in: same API, one container, `docker compose` only | Redis and Garage are replaced inside the app (milestone M2) |
| Base image | `python:3.15-slim-trixie` (Debian 13), the newest Python | Fall back to 3.14 if a required wheel is missing for 3.15 |
| Alpine | Considered, not chosen for now | musl means some backlog packages would have to compile from source, and upstream's nsjail setup is only proven on glibc; revisit once the starter image is stable |
| Packages | Start with a small set; everything else goes to a reactivation backlog | See "Python packages" and "Reactivation backlog" |
| Automerge | Everything Renovate can, after CI passes and a 3-day release age | Exceptions: new Python versions in the base image and major updates of the web framework |
| Dependency bot | Renovate in both repos | Dependabot can't follow the nsjail commit pin and needs an extra workflow to automerge |
| Versioning | SemVer tags (`1.4.2`, `1.4`, `1`) derived from Conventional Commits | The homelab's Renovate automerges patch and minor updates |
| Sandbox networking | Only what is needed: none | Sandbox network off, no `NET_ADMIN`, no iptables, the container sits on an internal-only Docker network |

**Still open**

- [x] GitHub owner name for the image path: `florianendel` (see decisions.md).
- [x] Session state across container restarts: memory only. The restart test shows a restart behaves like an expired session, which LibreChat already handles by re-uploading (see decisions.md, Q13).
- [ ] Which privileges nsjail really needs inside the LXC (tested in M4).

## Background

Upstream has had no commits since 16 May 2026, so its images are not rebuilt and keep collecting CVEs. Its release workflow only builds on a push, which makes a dormant repo a frozen image.

- **Activity:** `main` and `dev` both stop in mid-May 2026. Dependabot branches from June and July were never merged.
- **Open requests:** [issue #122](https://github.com/usnavy13/LibreCodeInterpreter/issues) (22 Oct 2026) asks for a rebuild over CVEs, with no visible reply.
- **Likely cause:** LibreChat now treats [ClickHouse/code-interpreter](https://github.com/ClickHouse/code-interpreter) as its official sandbox, first shipped in v0.8.7 (June 2026).

We fork instead of switching because the current service works with our LibreChat today. The official stack needs about 8 containers and KVM passed into the LXC.

### Why the current image is 6 GB and full of CVEs

Reading the upstream `Dockerfile` points to five causes, all fixable in a fork:

1. **Single-stage build:** compilers, `build-essential`, `cmake`, `git` and `*-dev` headers (including `linux-libc-dev`) stay in the final image after nsjail is compiled.
2. **Nine language toolchains:** Node.js, Go, Java plus Maven jars, C/C++, PHP plus Composer, Rust, Fortran, D and R.
3. **Heavy system tools:** LibreOffice, tesseract, ffmpeg, pandoc and SDL libraries in the Python layer.
4. **Dev tools in production:** the runtime installs the whole `requirements.txt`, including pytest, black, flake8, mypy and locust.
5. **Old build tooling pinned:** `pip<24.1`, `setuptools<70` and `packaging<24`. Setuptools before 70.0 is affected by CVE-2024-6345.

## Goals and success criteria

"Slim" is the guiding rule: fewer parts, fewer packages, fewer privileges, while LibreChat notices no difference.

**In scope**

- **Drop-in for LibreChat:** the same endpoints (`/exec`, `/upload`, `/download`, `/files`), the same auth (`X-API-Key` from LibreChat's `LIBRECHAT_CODE_API_KEY`; Basic auth from a key in the URL still works) and the same responses.
- **One container:** one named volume and a short `.env` file.
- **Languages:** Python and bash in nsjail. Python starts with numpy, pandas, matplotlib and openpyxl.
- **No network:** none inside the sandboxes, and no outbound connections from the container.
- **Automated updates:** from dependency bump to homelab deployment.

**Out of scope**

- Other languages and the dropped Python packages. They wait in the reactivation backlog.
- Multi-user features: the Redis-backed API key manager, the admin API and the admin dashboard. A single key from `.env` replaces them.
- Upstream's S3 state archival.

**Success criteria**

| Criterion | Target | Upstream today |
| --- | --- | --- |
| Image size, uncompressed | ≤ 500 MB | 6 GB |
| Services in the compose file | 1 | 3 (API, Redis, Garage) |
| Idle RAM of the whole stack | At least 50% below the baseline measured in M0 | Measured in M0 |
| Trivy, fixable CRITICAL and HIGH at publish | 0 | 100+ CRITICAL, 1,500+ HIGH |
| Outbound connections | None; the container runs on an internal-only network | Redis, S3 and optional sandbox egress |
| Tests | Unit, integration and Python/bash functional tests green | — |
| LibreChat end to end | CSV upload produces an inline chart and a downloadable `.xlsx`, also after a container restart | — |
| Freshness | Newest release no older than 8 days | Last build May 2026 |

"No CVEs" in practice means no fixable ones. A Debian base always carries some unfixed low and medium findings; those are tracked, not hidden.

## Image and code changes

The image is rebuilt from scratch on `python:3.15-slim-trixie`. nsjail is compiled in a separate stage, and Redis and S3 are replaced inside the app. The API LibreChat talks to stays exactly as it is.

### Build (Dockerfile)

1. **`nsjail-build` stage** on the same `python:3.15-slim-trixie` base, so the libraries match. It installs `build-essential`, `protobuf-compiler`, `libprotobuf-dev`, `libnl-route-3-dev`, `flex`, `bison`, `pkg-config` and `git`, and builds the commit pinned in `NSJAIL_REF`. Only the binary leaves this stage.
2. **`venv` stage:** a virtualenv in `/opt/venv` holding the pinned app and sandbox requirements. Installs use `--only-binary=:all:`, so nothing compiles and a missing Python 3.15 wheel fails the build loudly.
3. **Runtime stage:** `python:3.15-slim-trixie` plus only the shared libraries nsjail needs at runtime (the libprotobuf and libnl-route-3 runtime packages). Then the nsjail binary, the venv and the app are copied in.
4. **No build or install tools at runtime:** no compilers and no iptables. pip, setuptools and wheel are uninstalled from the final image, since nothing installs packages at runtime anyway.
5. **Hardening kept:** the setuid/setgid stripping, the non-root `codeuser`, `SANDBOX_UID` and the seccomp profiles, all unchanged.
6. **Metadata:** OCI labels plus a buildx SBOM and provenance stored with the image.

### Code

1. **Languages:** `src/config/languages.py` keeps only `py` and `bash`.
2. **Files on the local volume:** a local storage backend behind the file service replaces S3. Files live under `/data/files`, and the existing cleanup task removes them when they expire. `boto3` and the S3 config leave the image.
3. **State in the process:** the eight modules that use Redis keep their code. When no `REDIS_URL` is set, they get an in-process, Redis-compatible client (`fakeredis`). fakeredis is mainly a testing library and loses state on restart. If a restart test in M2 shows LibreChat stumbling over lost sessions, a small SQLite store on the volume replaces it; `aiosqlite` is already a dependency.
4. **Single-user auth:** one API key from `.env`. The admin API, the admin dashboard (`/admin-dashboard`), the dashboard metrics endpoints and S3 state archival are removed.
5. **No network:** `ENABLE_SANDBOX_NETWORK=false` is the fixed default, so sandboxes run in an empty network namespace. The egress allowlist proxy and its iptables rules are removed, along with the need for `NET_ADMIN`.
6. **Less RAM:** one pre-warmed Python REPL instead of five (`SANDBOX_POOL_PY=1`), one uvicorn worker and a memory limit in the compose file.
7. **Dependencies:** runtime packages stay in `requirements.txt`; test and lint tools move to `requirements-dev.txt`. Upstream's pins on old pip, setuptools and packaging versions are dropped.

### Python packages

The sandbox starts with four packages and their dependencies:

| Package | What it covers |
| --- | --- |
| numpy | Arrays and numerics |
| pandas | Tables, CSV and data cleaning |
| matplotlib | Charts as PNG and SVG, fonts included |
| openpyxl | Reading and writing Excel files |

The app itself needs fastapi, uvicorn, pydantic, pydantic-settings, httpx, structlog, python-multipart, psutil, Unidecode, python-dotenv and python-dateutil, plus `redis` and `fakeredis` for the state layer.

### Reactivation backlog

These capabilities existed upstream and come back one PR at a time when needed. Each PR has to keep the size and CVE gates green and states the size it adds.

| Capability | Needs | Note |
| --- | --- | --- |
| Statistics and science | scipy, statsmodels, scikit-learn, sympy, networkx | Most-requested upstream area; scipy is large |
| Nicer charts | seaborn, plotly | Small; seaborn is the first candidate |
| Formatted Excel export | XlsxWriter | Small |
| Parquet and Arrow | pyarrow | Large |
| PDF read and write | pypdf, pdfminer.six, reportlab | Python only |
| PDF to image | pdf2image and poppler-utils | Adds system packages |
| Word and PowerPoint | python-docx, python-pptx, mammoth, docx2txt | Python only |
| Office conversion (docx to PDF) | LibreOffice | Very large; upstream issue #116 asked for it |
| OCR | pytesseract and tesseract-ocr | Adds system packages |
| Image processing | opencv-python-headless, scikit-image, imageio | Large |
| Audio and video | ffmpeg, SpeechRecognition, pygame | Large, adds system packages |
| HTML and XML parsing | beautifulsoup4, lxml | Small |
| Utilities | faker, qrcode, python-barcode, wordcloud, CairoSVG, rich, Jinja2, crypto libraries | Pick individually |
| HTTP clients in the sandbox | requests, httpx | Pointless while the sandbox has no network |
| Runtime package installs | pip plus sandbox network | Conflicts with the no-network decision |
| Programmatic tool calling | `ptc_server.py`, `ptc_bash_server.py` | Python-only, so it stays in the image; M1 checks whether it works without network, otherwise it moves here |
| Other languages | Node.js (JS/TS), Go, Java, C/C++, PHP, Rust, Fortran, D, R | Each adds a full toolchain |

## Automation pipeline

&#91;embedded content: update pipeline · Renovate, CI, weekly rebuild, GHCR, homelab\]

Two paths lead to the same release job: a merged Renovate PR, and the weekly schedule that rebuilds without cache and releases only if the SBOM changed. Nothing reaches GHCR without passing the Trivy gate. Each release gets a SemVer tag, which the homelab's Renovate turns into an automerged update.

## Workflows, versioning and Renovate

Renovate is the dependency bot in both repos, and two GitHub workflows test and publish. On a private Free repo GitHub can't require the CI checks on `main`. Renovate's own automerge, which merges only after checks pass, is the gate, and all other changes also go through PRs.

Renovate was chosen over Dependabot for three reasons:

- **nsjail pin:** it can follow the nsjail commit pinned in the Dockerfile.
- **Automerge:** merging after green checks is built in, while Dependabot needs an extra workflow for it.
- **One tool:** the homelab already uses it.

Every action is pinned to a commit SHA, and CI uses only the built-in `GITHUB_TOKEN`.

### `ci.yml`: every PR and every push to `main`

1. Lint, type check and Bandit.
2. Unit and integration tests, including `tests/integration/test_librechat_compat.py` as the contract check against LibreChat.
3. Build the image without pushing it, then scan it with Trivy (fixable CRITICAL and HIGH fail the job). Results go to the job summary and an artifact, because the Security tab isn't available for private repos on Free.
4. Smoke test: run the single container on an internal-only Docker network and run the Python and bash functional tests against it, including a container restart. This also proves no outbound access is needed.
5. Report the image size and fail if it exceeds the budget (500 MB to start).

### `release.yml`: versions and publishing

- **Triggers:** a push to `main`, a weekly `schedule` (`cron: "17 3 * * 1"`, Monday 03:17 UTC) and `workflow_dispatch`.
- **Version from commits:** a short script in the repo (no third-party action) reads the Conventional Commits since the last tag. `feat` gives a minor release, `fix` (including `fix(deps)`) a patch, `!` or `BREAKING CHANGE` a major, and `chore`, `ci` and `docs` no release.
- **Weekly rebuild:** builds with `--pull --no-cache`, then compares the SBOM's package list with the last release. If anything changed (a Debian or Python security fix, for example), it publishes a patch release noted as a base refresh. If nothing changed, it publishes nothing.
- **Gate:** Trivy fails the release on any fixable CRITICAL or HIGH finding.
- **Tags:** `1.4.2`, `1.4`, `1` and `sha-<commit>`, plus a GitHub Release with generated notes. There is no `latest`; the homelab always pins a version.
- **Permissions:** `contents: read` by default; the release job gets `contents: write` (tags and releases) and `packages: write`.

### `renovate.json` in this repo

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": [
    "config:recommended",
    "docker:pinDigests",
    "helpers:pinGitHubActionDigests",
    ":dependencyDashboard",
    ":semanticCommits"
  ],
  "timezone": "Europe/Berlin",
  "schedule": ["before 6am on monday"],
  "minimumReleaseAge": "3 days",
  "automerge": true,
  "automergeType": "pr",
  "platformAutomerge": false,
  "packageRules": [
    {
      "matchFileNames": ["Dockerfile", "requirements.txt", "docker/requirements/**"],
      "semanticCommitType": "fix"
    },
    {
      "matchFileNames": ["requirements-dev.txt", ".github/**"],
      "semanticCommitType": "chore"
    },
    {
      "matchFileNames": ["docker/requirements/**"],
      "groupName": "sandbox python packages"
    },
    {
      "matchDatasources": ["docker"],
      "matchPackageNames": ["python"],
      "matchUpdateTypes": ["major", "minor"],
      "automerge": false,
      "dependencyDashboardApproval": true
    },
    {
      "matchPackageNames": ["fastapi", "pydantic", "pydantic-settings", "uvicorn"],
      "matchUpdateTypes": ["major"],
      "automerge": false
    }
  ],
  "customManagers": [
    {
      "customType": "regex",
      "managerFilePatterns": ["/^Dockerfile$/"],
      "matchStrings": ["ARG NSJAIL_REF=(?<currentDigest>[a-f0-9]{40})"],
      "datasourceTemplate": "git-refs",
      "depNameTemplate": "https://github.com/google/nsjail",
      "currentValueTemplate": "master"
    }
  ]
}
```

**What merges by itself:** everything else, majors included. That covers numpy, pandas, matplotlib, GitHub Actions, base-image digests and nsjail commits, once CI passes and the release is at least 3 days old. The functional tests exercise the real sandbox, so a breaking library update fails CI rather than reaching the homelab.

**What waits for approval on the Dependency Dashboard:**

- A new Python version in the base image (3.15 to 3.16), because wheels often lag behind.
- Major updates of fastapi, pydantic, pydantic-settings and uvicorn, which can change the API LibreChat depends on.

**Release types:** runtime updates are committed as `fix(deps)` and so produce patch releases. CI and dev-tool updates are `chore` and produce none.

Adjust `timezone` to your own. Check the field names against the Renovate docs for the version the hosted app runs; `managerFilePatterns` replaced the older `fileMatch`.

## Feasibility on GitHub Free (private repo)

A private repo on a free account runs this at no cost. It gives up branch protection, the Security tab and artifact attestations; the plan covers each with Renovate's own merge gate, job summaries and buildx SBOMs.

| Component | Private repo on GitHub Free | What the plan does about it | Source |
| --- | --- | --- | --- |
| Actions minutes | 2,000 minutes a month | Estimated use about 300 minutes a month (see below) | [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) |
| Runner hardware | 2 vCPU, 8 GB RAM, 14 GB SSD (public repos get 4 vCPU and 16 GB) | Enough for a ≤ 500 MB image | [Runner specs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) |
| Branch protection and rulesets | Not available for private repos on Free | Renovate merges only after green checks; nobody pushes to `main` directly | [Rulesets availability](https://docs.github.com/en/enterprise-server@3.19/code-security/concepts/code-scanning/merge-protection) |
| Code scanning (Security tab) | Public repos only on Free | Trivy report in the job summary and as an artifact | [Private repo enablement](https://docs.github.com/en/code-security/reference/code-scanning/troubleshoot-analysis-errors/private-repository-enablement) |
| Artifact attestations | Public repos only on Free | buildx SBOM and provenance stored with the image | [Security features](https://docs.github.com/en/code-security/getting-started/github-security-features) |
| GHCR | Container storage and bandwidth "currently free", with at least a month's notice before any change | Pulls need a token while the image is private | [Packages billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages) |
| Renovate (self-hosted GitHub Action, decided 2026-12-07 instead of the Mend app) | Actions minutes only | `RENOVATE_TOKEN` secret | [renovatebot/github-action](https://github.com/renovatebot/github-action) |
| Scheduled workflows | The documented 60-day auto-disable applies to public repos | Nothing needed while private | [Disable and enable workflows](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows) |

### Build budget

One build of the slim image should take 10–15 minutes on a 2-core runner (an estimate). A month with four weekly rebuilds, about ten PR runs and a few releases comes to about 20 runs, or roughly 300 minutes. That is well under 2,000.

### Repo setup

- **New private repo:** a clone pushed with upstream kept as the `upstream` git remote. A fork of a public repo can't be made private anyway.
- **License:** keep upstream's Apache-2.0 `LICENSE` and note the changes in the README.
- **Install Renovate** on this repo and on the homelab repo only.

### Going public later

Switching visibility brings unmetered Actions minutes and 4-core runners. It also enables rulesets (then require the CI checks on `main`), the Security tab and attestations. Make the GHCR package public in the same step so the homelab no longer needs a token. One new duty comes with it: the 60-day inactivity rule, which Renovate's weekly merges keep from triggering.

## Homelab deployment

In the Proxmox LXC the stack shrinks to one service on an internal-only network, and the homelab repo's Renovate moves its pinned version forward. The LXC keeps `nesting=1` (and `keyctl=1`) for Docker.

```yaml
services:
  code-interpreter:
    image: ghcr.io/<owner>/librecodeinterpreter-slim:1.0.0
    restart: unless-stopped
    init: true
    env_file: .env          # API_KEY=..., no Redis or S3 settings
    volumes:
      - code-data:/data
    cap_add: [SYS_ADMIN]    # nsjail namespaces; no NET_ADMIN
    security_opt: [apparmor:unconfined]
    mem_limit: 1g
    networks: [librechat-code]

networks:
  librechat-code:
    external: true          # docker network create --internal librechat-code

volumes:
  code-data:
```

1. **Network:** create `librechat-code` once with `--internal`, and attach LibreChat's API container to it as well. LibreChat reaches `http://code-interpreter:8000`; the code interpreter has no route out and publishes no host port.
2. **LibreChat settings:** `LIBRECHAT_CODE_BASEURL=http://code-interpreter:8000` and `LIBRECHAT_CODE_API_KEY=<API_KEY>` (sent as `X-API-Key`; the API has no `/v1` prefix). A key embedded in the URL also still works as Basic auth for older LibreChat versions.
3. **Private image pulls:** `docker login ghcr.io` with a classic personal access token limited to `read:packages`. This token never goes into the code repo's CI.
4. **Homelab Renovate:** a host rule for `ghcr.io` with the same read-only token, and a package rule that automerges patch and minor versions of `librecodeinterpreter-slim` and leaves majors for review. Your existing deploy step applies the merged version.
5. **Privileges:** start with `SYS_ADMIN` plus `apparmor:unconfined`. If nsjail can't create its namespaces in the nested LXC, fall back to `privileged: true`; that is no worse than today.
6. **Check:** `/health` lists only `py` and `bash`; LibreChat charts an uploaded CSV and offers the `.xlsx` for download, also after `docker compose restart`.
7. **Clean up:** once it has run cleanly for a week, remove the old Redis and Garage services and their volumes.
8. **Roll back** by pinning the previous version in the compose file.

## Risks and mitigations

The biggest long-term risk is still LibreChat changing its Code API. The biggest new one is the in-process state layer.

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| LibreChat changes the Code API contract | Medium | Code runs or file transfers break after a LibreChat upgrade | Pin the LibreChat version; read release notes before upgrading; contract tests in CI; ClickHouse stack as fallback |
| In-process state loses sessions and file metadata on restart | Medium | LibreChat references files that are gone | Restart test in CI and M2; switch to the SQLite store if it matters |
| A Python 3.15 wheel is missing for a needed package | Medium | Build fails | `--only-binary` makes it fail loudly; stay on 3.14 for that release; Python bumps need approval |
| A bad update passes CI and automerges | Low–medium | Broken image reaches the homelab | 3-day minimum release age; functional tests on the real sandbox; homelab rollback by version pin |
| Nothing enforces CI on `main` (private repo on Free) | Medium | An untested change gets published | Only Renovate and PRs touch `main`; the release job reruns the tests and the Trivy gate before publishing |
| A compromised GitHub Action in CI | Low–medium | Stolen token or a poisoned image | Actions pinned by SHA, least-privilege permissions, no personal tokens in CI. In March 2026 attackers force-pushed 76 of 77 `trivy-action` tags ([Aqua advisory](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)) |
| An unfixed CRITICAL or HIGH CVE in Debian blocks releases | Medium | No new images | Gate on fixable findings only; `.trivyignore` entries need a reason and a review date |
| nsjail fails in the LXC without `privileged` | Medium | Stay on `privileged: true` | No worse than today; record which flags work |
| The fork drifts further from upstream | High | Upstream fixes are harder to take over | Upstream is dormant; cherry-pick selectively |
| GHCR introduces pricing | Low | Hosting cost | At least a month's notice; mirror to another registry if needed |
| Maintainer time runs short | Medium | Updates pile up | Broad automerge; small, focused PRs |

## Milestones and effort

Setup takes roughly 3–5 days of work; the single-container step (M2) is about half of it. Hours are estimates for one person.

| Milestone | Work | Effort | Done when |
| --- | --- | --- | --- |
| M0 Baseline and automation | Private repo, Renovate, SHA-pinned workflows; measure size, idle RAM and CVEs of today's stack | 2–3 h | Baseline numbers recorded; Renovate onboarding PR merged |
| M1 Slim image | `python:3.15-slim-trixie`, multi-stage build, starter packages, `py` and `bash` only, sandbox network off, dev dependencies split, size and Trivy gates on; check programmatic tool calling | 1 day | Image ≤ 500 MB; tests green; 0 fixable CRITICAL and HIGH |
| M2 Single container | Local file storage, in-process state, single API key, admin API, dashboard and archival removed, one-service compose file, restart test | 2–3 days | Compose has one service; the LibreChat end-to-end test passes, also after a restart; memory-only vs SQLite decided |
| M3 Releases | Versioning script, GitHub Releases, weekly SBOM-diff rebuild | 2–4 h | A weekly base refresh produces a patch release on its own |
| M4 Homelab cut-over | Internal network, read-only token, homelab Renovate rules, privilege test, old services removed | 2–3 h | Homelab Renovate automerges a patch release and it deploys |
| Backlog | One capability per PR from the reactivation backlog | About 30 min each | Size and CVE gates still green |
| Ongoing | Dependency Dashboard approvals and failed builds | About 15 min a week | — |

## Sources

- [usnavy13/LibreCodeInterpreter](https://github.com/usnavy13/LibreCodeInterpreter): repo, Dockerfile, compose file and source, cloned 7 Dec 2026; [open issues](https://github.com/usnavy13/LibreCodeInterpreter/issues)
- [ClickHouse/code-interpreter](https://github.com/ClickHouse/code-interpreter) and [LibreChat Code Interpreter docs](https://www.librechat.ai/docs/configuration/tools/code_interpreter)
- [Python official image, `3.15-slim` tag](https://hub.docker.com/layers/library/python/3.15-slim)
- [How use of GitHub Actions is measured](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- [GitHub-hosted runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
- [How use of GitHub Packages is measured](https://docs.github.com/en/billing/concepts/product-billing/github-packages)
- [Code scanning in private repositories](https://docs.github.com/en/code-security/reference/code-scanning/troubleshoot-analysis-errors/private-repository-enablement)
- [GitHub security features by plan (artifact attestations)](https://docs.github.com/en/code-security/getting-started/github-security-features)
- [Rulesets availability by plan](https://docs.github.com/en/enterprise-server@3.19/code-security/concepts/code-scanning/merge-protection)
- [Disabling and enabling a workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)
- [Mend Renovate GitHub App](https://github.com/apps/renovate) and [hosted app configuration](https://docs.renovatebot.com/mend-hosted/hosted-apps-config/)
- [Renovate Docker docs (digest pinning)](https://docs.renovatebot.com/docker/)
- [Trivy supply-chain advisory GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)
