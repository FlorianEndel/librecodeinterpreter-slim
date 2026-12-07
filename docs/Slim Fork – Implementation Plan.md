# Slim Fork – Implementation Plan

Dec 7, 2026 · derived from `docs/Slim Fork – Project Plan.md`

This document turns the project plan into ordered, checkable work. It does not change any decision in the project plan. Where this plan goes beyond it, the text says so and marks it **[Assumption]** or **[Proposal]**. Questions that need Florian's answer are collected in [Open questions](#open-questions) and referenced inline as **Q1**, **Q2** and so on.

**How this was checked.** The local folder currently holds only `docs/`. File paths and line references below come from a shallow clone of upstream `usnavy13/LibreCodeInterpreter` at `16474a4` (16 May 2026, the last commit), read on 7 Dec 2026. Re-check them after the clone in phase 0, since nothing guarantees `main` is still at that commit.

---

## 0. Working rules

Florian's standing rules for this project (7 Dec 2026):

- Every todo is planned in `docs/todo/<nn>-<slug>.md` with a heading, goal, branch, links to docs, a checklist and a "done when". The files `00` to `09` follow the PR sequence in section 4.
- Checked items get the commit hash: `- [x] task (abc1234)`. A finished file moves to `docs/done/` with `git mv`.
- One feature branch per todo, small granular commits.
- Keep it simple and short; no long scripts.

---

## 1. Findings from the upstream code that the project plan doesn't cover

These came up while mapping the plan onto the actual source. Each one is folded into the phases below.

| # | Finding | Where | Consequence for the plan |
| --- | --- | --- | --- |
| F1 | Upstream S3 storage was invisible to the sandbox. Local files under `/data` won't be: nsjail runs with `--chroot /` and no mount namespace of its own, and the executor hides sensitive paths by mounting a 1 KB tmpfs over each one (`/var/lib/code-interpreter/sandboxes`, `/app/data`, `/app/src`, ...). | `src/services/sandbox/executor.py` ~L113–130 | **Security-relevant.** `/data` (files, SQLite) must be added to that tmpfs mask list and owned/mode `0700` by a UID the sandbox doesn't run as. Add a functional test that tries to read `/data` from inside a sandbox. |
| F2 | The REPL persists Python variables between executions with `cloudpickle` and `lz4`. Both are in upstream's `python-core.txt`, not in the plan's four packages. Without them the REPL silently falls back and session state persistence stops working. | `docker/repl_server.py` L35–47, `src/services/state.py` | **[Proposal]** add `cloudpickle` and `lz4` to the starter sandbox set (both small). Needs Q4. |
| F3 | Several modules create their own Redis client from the URL instead of using the shared pool (`file.py` L31, `session.py`, `config_validator.py`). Separate `fakeredis` clients only share data if they share one `FakeServer`. | `src/core/pool.py`, `src/services/file.py`, `src/services/session.py`, `src/utils/config_validator.py` | A single factory (e.g. `src/core/state_backend.py`) must hand out clients bound to one process-wide `FakeServer`, and every `redis.from_url(...)` call must go through it. |
| F4 | The Redis commands in use are `hset/hgetall`, `sadd/smembers`, `setex/expire`, `incr`, `pipeline` and one `scan_iter`. No Lua (`eval`), no Redis pub/sub (the event bus is in-process). | grep over `src/` | `fakeredis` covers all of these; no `fakeredis[lua]` extra needed. Lowers the M2 risk. |
| F5 | The sandbox gets `PATH=/usr/local/bin:/usr/bin:/bin` and runs `python3 -`. In `python:3.15-slim` that is the bare interpreter, not the venv with numpy and pandas. | `executor.py` `_build_sanitized_env` ~L198; `languages.py` `py` entry | The sandbox `PATH` must start with the sandbox venv's `bin/`, or the venv must be the image's default `python3`. Needs Q3. |
| F6 | The REPL pre-imports a long list (scipy, seaborn, networkx, statsmodels, ...). Missing modules are caught, but each failed import costs start-up time and log noise. | `docker/repl_server.py` `preload_libraries()` | Trim the preload list to the starter packages; backlog PRs add their own lines back. |
| F7 | The presigned-URL methods in `file.py` (`upload_file`, `confirm_upload`, presigned download) are not called by any route. Upload and download go through `store_uploaded_file` and `get_file_content` and stream through the API. | `src/services/file.py`, `src/api/files.py` | Local storage only needs the streaming methods. The presigned ones are deleted, not ported. |
| F8 | The app process runs as **root** in the container (there is no `USER` line); it needs that for `unshare --mount` and `mount --bind`. `codeuser` (1001) only owns `/mnt/data`, and sandboxes run as `SANDBOX_UID`. | `Dockerfile`, `executor.py` | The project plan's "non-root `codeuser`" means the sandbox side. Keeping the API itself as root is unchanged from upstream; making it non-root is out of scope (it would need capabilities rather than root). Noted so nobody expects otherwise. |
| F9 | `requests` is in `requirements.txt` but not imported anywhere in `src/` or `docker/`. `aiosqlite` is used only by the metrics service. | `requirements.txt`, `src/services/metrics.py` | Drop `requests`. Keep `aiosqlite` only if the SQLite state store (open question in the project plan) or the metrics service survives. See Q6. |
| F10 | The `/health` snapshot and several tests hard-code all 12–13 languages. | `tests/snapshots/supported_languages.json`, `tests/unit/test_language_config.py`, `tests/unit/test_nsjail_config.py`, `tests/functional/test_exec_languages.py` | Part of M1: these must be cut down, not just skipped. |
| F11 | Upstream CI runs on Python 3.11, on PRs only, with unpinned `@v4` actions and no image build. | `.github/workflows/ci.yml` | Both workflows are rewritten, not edited. |
| F12 | Upstream mounts tmpfs at `/app/data` (metrics DB) and a volume at `/var/lib/code-interpreter/sandboxes`. | `docker-compose.yml` | **[Proposal]** keep sandbox working dirs on a tmpfs or under the container's writable layer, and only the file store (and optional SQLite) on the `/data` volume. |

---

## 2. Target layout

**[Proposal]** What the repo should look like at the end of M2. Paths that exist upstream keep their names so cherry-picks stay easy.

```
.github/
  workflows/ci.yml            # rewritten (M0/M1)
  workflows/release.yml       # rewritten (M3)
renovate.json                 # from the project plan (M0)
.trivyignore                  # empty to start; each entry has reason + review date
Dockerfile                    # rewritten, 3 stages (M1)
docker-compose.yml            # one service (M2)
.env.example                  # short (M2)
requirements.txt              # app runtime only (M1)
requirements-dev.txt          # pytest, black, flake8, mypy, bandit (M1)
docker/
  requirements/sandbox.txt    # numpy, pandas, matplotlib, openpyxl (+ cloudpickle, lz4 per Q4)
  repl_server.py, ptc_server.py, ptc_bash_server.py, entrypoint.sh, nsjail-base.cfg, security-profiles.json
scripts/
  next_version.py             # Conventional Commits -> SemVer (M3)
  sbom_diff.py                # package-list diff for the weekly rebuild (M3)
  ci/wait_for_api.sh          # kept
src/
  core/state_backend.py       # new: Redis or shared FakeServer (M2)
  services/storage/local.py   # new: local file backend (M2)
  ... (admin, dashboard, archival, egress, S3 removed)
tests/ (pruned to py/bash; new restart and /data-isolation tests)
docs/
  Slim Fork – Project Plan.md
  Slim Fork – Implementation Plan.md
  (upstream docs trimmed to what still applies)
```

Removed entirely: `dashboard/`, `garage.toml`, `docker/redis/`, `docker-compose.override.example.yml`, `scripts/admin_cli.py`, `scripts/api_key_cli.py`, `scripts/metrics_cli.py`, `scripts/load_test/`, `scripts/locustfile.py`, `scripts/perf_test.py`, `docker/requirements/{go.mod,nodejs.txt,rust-Cargo.toml,python-*.txt}`, `.github/dependabot.yml`.

---

## 3. Phases

Each phase ends with a PR (or a few) merged to `main`. Estimates are the project plan's, adjusted where a finding adds work.

### Phase 0 – Repo, baseline and automation skeleton (M0, 2–3 h)

**Goal:** a private repo that is a faithful copy of upstream, Renovate onboarded, CI skeleton running, and baseline numbers recorded.

| # | Task | Files / components | Done when |
| --- | --- | --- | --- |
| 0.1 | Create the private GitHub repo `librecodeinterpreter-slim` under the chosen owner (**Q1**). | GitHub | Repo exists, private. |
| 0.2 | Turn this folder into the repo: clone upstream, keep its history, add `upstream` remote, move the existing `docs/` files in, push `main`. **[Assumption]** this folder becomes the repo root (**Q2**). | local folder | `git remote -v` shows `origin` and `upstream`; upstream history is intact. |
| 0.3 | Record the upstream commit SHA the fork starts from in the README. | `README.md` | SHA documented. |
| 0.4 | License: keep `LICENSE` (Apache-2.0); add a "Changes from upstream" section to the README (Apache-2.0 §4b requires stating changes). | `README.md` | Section present. |
| 0.5 | Delete `.github/dependabot.yml`; add `renovate.json` exactly as in the project plan; install the Mend Renovate app on this repo only. | `.github/dependabot.yml`, `renovate.json` | Renovate onboarding PR merged; Dependency Dashboard issue exists. |
| 0.6 | Add a minimal `ci.yml`: lint and unit tests on the current upstream code, all actions pinned by SHA, `permissions: contents: read`. This gives Renovate's automerge something to wait on from day one. | `.github/workflows/ci.yml` | CI runs green on a PR. |
| 0.7 | Repo settings that Free still allows: disable "Allow merge commits" or pick one merge style, enable "Automatically delete head branches", restrict Actions to "selected actions" if desired. Merge commits (see `docs/decisions.md`, Q12), so the granular Conventional Commits that phase 3 reads stay on `main`. | GitHub settings | Settings recorded in README. |
| 0.8 | **Baseline** on the homelab (Florian runs these; **Q9**): `docker image inspect` size, `docker stats --no-stream` idle RAM for api + redis + garage summed after 10 min idle, Trivy counts (`trivy image --severity CRITICAL,HIGH --ignore-unfixed` and without `--ignore-unfixed`). | `docs/baseline.md` (new) | Numbers committed; success criterion "50% below baseline" now has a number. |

**Checks before moving on:** Renovate opened its first PRs; CI is required by convention (nobody pushes to `main`).

### Phase 1 – Slim image (M1, ~1 day, likely 1.5 with F1–F6)

**Goal:** an image ≤ 500 MB on `python:3.15-slim-trixie` that runs `py` and `bash` with the network off, still using Redis and S3 (those go in phase 2). Keeping M1 and M2 separate means the image work can be tested against the unchanged compose file first.

#### 1A. Dependencies

| # | Task | Files | Notes |
| --- | --- | --- | --- |
| 1.1 | Split `requirements.txt` into runtime and dev. Runtime: fastapi, uvicorn[standard], pydantic, pydantic-settings, httpx, structlog, python-multipart, psutil, Unidecode, python-dotenv, python-dateutil, redis, aiosqlite (until Q6), boto3 (until phase 2). Dev: pytest, pytest-asyncio, pytest-cov, pytest-mock, black, flake8, mypy, bandit. Drop `requests` (F9) and `locust`. | `requirements.txt`, `requirements-dev.txt` | Exact pins (`==`) everywhere so Renovate has something to bump. |
| 1.2 | Create `docker/requirements/sandbox.txt` with numpy, pandas, matplotlib, openpyxl (+ cloudpickle, lz4 per **Q4**), exact pins. Delete the other `docker/requirements/*` files. | `docker/requirements/` | Renovate's "sandbox python packages" group already matches this path. |
| 1.3 | Check that every pinned package has a cp315 manylinux wheel before writing the Dockerfile: `pip download --only-binary=:all: --python-version 3.15 --platform manylinux_2_28_x86_64 -r ...`. If one is missing, fall back to `python:3.14-slim-trixie` for this release, as the plan says. | local / CI | Result written into the PR description. |

#### 1B. Dockerfile

Rewritten from scratch. **[Proposal]** single `ARG PYTHON_IMAGE=python:3.15-slim-trixie@sha256:…` at the top, used by all three stages, so Renovate updates one digest and the stages can't drift apart.

| # | Stage / task | Details |
| --- | --- | --- |
| 1.4 | `nsjail-build` | `apt-get install --no-install-recommends build-essential protobuf-compiler libprotobuf-dev libnl-route-3-dev flex bison pkg-config git`; `git clone` + `git checkout ${NSJAIL_REF}`; `make -j$(nproc)`. Keep `ARG NSJAIL_REF=<40-hex>` on one line so the Renovate regex matches. Output: `/nsjail`. |
| 1.5 | `venv` | `python -m venv /opt/venv` (app) and, per **Q3**, `/opt/sandbox-venv` (sandbox). `pip install --no-cache-dir --only-binary=:all:`. **[Proposal]** no `--require-hashes` for now: Renovate doesn't maintain them for plain requirements files without pip-compile, and the `--only-binary` gate already prevents source builds. |
| 1.6 | runtime | Same base. `apt-get install --no-install-recommends libprotobuf32t64 libnl-route-3-200` (**[Assumption]** trixie package names; confirm with `ldd /nsjail` in the build stage and copy exactly what it lists). Confirm `unshare` and `mount` (util-linux, `mount`) are present in slim, since the executor wrapper needs them (F8). Copy `/nsjail` → `/usr/local/bin/nsjail`, both venvs, `docker/*.py`, `entrypoint.sh`, `src/`. |
| 1.7 | Strip | `pip uninstall -y pip setuptools wheel` from both venvs **and** from the base interpreter (`/usr/local/lib/python3.15/site-packages`), then `rm -rf /root/.cache`. Then the existing setuid/setgid strip (`find / ... -perm -4000 -o -perm -2000 ... chmod u-s,g-s`). |
| 1.8 | Users and dirs | Keep upstream's `codeuser` (1001), `SANDBOX_UID` (default 1002 per `.env.example`), `/mnt/data`, `/var/lib/code-interpreter/{sandboxes,empty_proc}`. New: `/data` owned by root, mode `0700` (F1). |
| 1.9 | Fonts | matplotlib ships DejaVu Sans in its wheel, so no `fonts-*` package is needed for charts. **[Assumption]** Unicode beyond DejaVu (e.g. CJK) is not a requirement. |
| 1.10 | Metadata | OCI labels (`org.opencontainers.image.source/revision/version/licenses=Apache-2.0`); `docker buildx build --sbom=true --provenance=mode=max` in CI. |
| 1.11 | `.dockerignore` | Exclude `tests/`, `docs/`, `scripts/` except what the image needs, `.git`, `requirements-dev.txt`. |

#### 1C. Code

| # | Task | Files |
| --- | --- | --- |
| 1.12 | Languages: keep only `py` and `bash` in `LANGUAGES`. Remove the matching entries from `NsjailConfig._LANGUAGE_BIND_MOUNTS` and the per-language `PATH`/env branches in `_build_sanitized_env` (Java, Go, PHP, Rust). | `src/config/languages.py`, `src/services/sandbox/nsjail.py`, `src/services/sandbox/executor.py` |
| 1.13 | Sandbox Python: point the `py` sandbox at the sandbox venv (`PATH=/opt/sandbox-venv/bin:/usr/local/bin:/usr/bin:/bin`, F5). Same for the REPL pool's start command and `ptc_server.py`. Test: `import numpy, pandas, matplotlib, openpyxl` inside a sandbox. | `executor.py`, `src/services/sandbox/pool.py`, `repl_executor.py`, `docker/entrypoint.sh` |
| 1.14 | Trim the REPL preload list to the sandbox packages (F6). | `docker/repl_server.py` |
| 1.15 | Network off: make `ENABLE_SANDBOX_NETWORK` default `false` and refuse to start if it's set to `true` (**[Proposal]**: a hard error is clearer than silently ignoring it). Delete `egress_proxy.py`, `egress_firewall.py`, the iptables cleanup in `main.py` shutdown (~L224), the `skill_deps_path` settings and the skill-deps branch in `_build_sanitized_env`. | `src/config/__init__.py`, `src/config/sandbox.py`, `src/services/sandbox/egress_*.py`, `src/main.py`, `executor.py` |
| 1.16 | Lower defaults: `SANDBOX_POOL_PY=1`, one uvicorn worker. | `src/config/__init__.py` / `src/config/sandbox.py`, `src/main.py` |
| 1.17 | Programmatic tool calling: run `tests/functional/test_ptc.py` against the new image with the network off. If it passes, keep `ptc_server.py`, `ptc_bash_server.py`, `src/api/programmatic.py`, `src/services/programmatic.py`. If not, move them to the backlog (project plan decision). See also **Q5**. | `docker/ptc_*.py`, `src/api/programmatic.py`, `src/services/programmatic.py` |

#### 1D. Tests and CI gates

| # | Task | Files |
| --- | --- | --- |
| 1.18 | Prune tests to `py`/`bash`: update `tests/snapshots/supported_languages.json` and `exec_response_compiled.json` (delete), `test_language_config.py`, `test_nsjail_config.py`, `test_exec_languages.py`; delete `test_egress_proxy.py`. Don't `skip` them; remove the cases (F10). | `tests/` |
| 1.19 | New functional test: from inside a `py` and a `bash` sandbox, `socket.create_connection(("1.1.1.1", 53))` and `curl` fail, and `ls /data` shows nothing (F1 is only fully relevant after phase 2, but the test can land now). | `tests/functional/test_isolation.py` (new) |
| 1.20 | CI: extend `ci.yml` to the five steps of the project plan: lint/mypy/Bandit; unit + integration (incl. `test_librechat_compat.py`); buildx build with `load: true`; Trivy on fixable CRITICAL/HIGH; smoke test on an `--internal` Docker network with the functional tests; image-size gate (fail > 500 MB). Python version in CI = image version. | `.github/workflows/ci.yml` |
| 1.21 | Trivy: install the binary at a pinned version and verify its checksum/cosign signature, or use `aquasecurity/trivy-action` pinned to a SHA published **after** the March 2026 incident (GHSA-69fq-xp46-6x23). **[Proposal]** the binary route, since it removes one third-party action from the trust chain. Cache the vulnerability DB with `actions/cache`. Results: `--format table` to `$GITHUB_STEP_SUMMARY`, SARIF/JSON uploaded as an artifact. | `ci.yml` |
| 1.22 | Smoke-test compose for CI only: the existing Redis + Garage compose stays usable during phase 1. **[Assumption]** CI's smoke test runs the three-service compose in phase 1 and switches to one service in phase 2. | `docker-compose.yml`, `ci.yml` |

**Exit criteria (from the plan):** image ≤ 500 MB; tests green; 0 fixable CRITICAL/HIGH; PTC decision written down.

### Phase 2 – Single container (M2, 2–3 days)

**Goal:** Redis, Garage and S3 gone; one service; LibreChat end to end green, also after a restart; memory-only vs SQLite decided.

Order matters here: state backend first (it unblocks file metadata), then file storage, then auth/admin removal, then compose.

#### 2A. State backend

| # | Task | Files |
| --- | --- | --- |
| 2.1 | New `src/core/state_backend.py`: `get_async_client()` returns `redis.asyncio.Redis.from_url(REDIS_URL)` when `REDIS_URL` is set, else a `fakeredis.aioredis.FakeRedis(server=_SHARED_SERVER, decode_responses=True)` bound to one module-level `FakeServer` (F3). Also a sync variant for `config_validator.py`. | new file |
| 2.2 | Route every client creation through it: `core/pool.py` (`RedisPool._initialize`), `services/file.py` L31, `services/session.py`, `services/auth.py`, `services/state.py`, `services/health.py`, `utils/config_validator.py`. Grep for `redis.from_url` and `ConnectionPool` until none remain outside `state_backend.py`. | 8 modules |
| 2.3 | `get_redis_url()` in `src/config/__init__.py` returns `None` when unset instead of building `redis://localhost:6379`. Remove `REDIS_HOST/PORT/PASSWORD` from `.env.example`; keep `REDIS_URL` as an undocumented escape hatch, or drop the `redis` package entirely if Q7 says so. | `src/config/__init__.py`, `src/config/redis.py` |
| 2.4 | Health: the Redis check reports `backend: memory` instead of pinging a server. | `src/services/health.py`, `src/api/health.py` |
| 2.5 | Unit tests run against the fake backend by default (they may already mock Redis; check `tests/conftest.py`). | `tests/conftest.py`, `tests/unit/test_session_service.py`, `test_state_service.py` |

#### 2B. Local file storage

| # | Task | Files |
| --- | --- | --- |
| 2.6 | New `src/services/storage/local.py` with the operations `file.py` actually uses: `put(key, bytes|stream)`, `get(key) -> bytes`, `copy_to_path(key, dest)`, `delete(key)`, `delete_prefix(prefix)`, `exists(key)`. Keys keep upstream's object-key layout so `file.py` logic stays the same. Root: `FILE_STORAGE_PATH`, default `/data/files`. | new file |
| 2.7 | Path safety: resolve every key under the root and reject `..`, absolute paths and symlinks (`os.path.realpath` prefix check). Write via temp file + `os.replace` so a crash never leaves half a file. Directory mode `0700`, files `0600`. | `local.py` |
| 2.8 | Rewire `FileService`: replace each `self.s3_client.*` call (head/create bucket, put/get/delete object, paginator, download_file) with the backend. Delete the presigned-URL methods (F7) and `_ensure_bucket_exists`. | `src/services/file.py` |
| 2.9 | Other S3 users: `api/exec.py`, `api/files.py`, `api/health.py`, `services/execution/runner.py`, `services/orchestrator.py`, `services/cleanup.py`, `services/session.py`, `services/state.py`, `dependencies/services.py`, `config/resources.py`, `utils/logging.py`, `utils/config_validator.py`. Remove `src/config/s3.py`, `boto3`/`botocore` from requirements, S3 fields from settings. | listed |
| 2.10 | Cleanup: confirm the existing cleanup task deletes expired files on disk (it calls `cleanup_session_files`, which now uses `delete_prefix`). Add an orphan sweep at start-up: files on disk with no metadata (inevitable with memory-only state after a restart) are deleted. | `src/services/cleanup.py` |
| 2.11 | **Sandbox can't see `/data`** (F1): add `mount -t tmpfs -o size=1k tmpfs /data &&` to the executor's wrapper command, next to the existing masks. The isolation test from 1.19 now has teeth. | `src/services/sandbox/executor.py` |

#### 2C. Single-user auth and removals

| # | Task | Files |
| --- | --- | --- |
| 2.12 | Auth: keep `x-api-key` and Basic auth (the key as username, as LibreChat sends it) against one `API_KEY`. Keep `API_KEYS` (comma list) only if it costs nothing (**[Proposal]** drop it). Keep `AUTH_ENABLED` (it's already there). Compare with `hmac.compare_digest`. | `src/services/auth.py`, `src/dependencies/auth.py`, `src/models/api_key.py` |
| 2.13 | Remove: `src/api/admin.py`, `src/api/dashboard_metrics.py`, `src/services/api_key_manager.py`, `src/services/state_archival.py`, `dashboard/`, the `StaticFiles` mount and admin router in `src/main.py`, `MASTER_API_KEY`, `scripts/admin_cli.py`, `scripts/api_key_cli.py`. | listed |
| 2.14 | Metrics: decide per **Q6**. **[Proposal]** remove `src/services/metrics.py`, `src/middleware/metrics.py`, `src/models/metrics.py` and `aiosqlite` with the dashboard, and keep structlog lines for each execution. | listed |
| 2.15 | HTTPS: per **Q8**, **[Proposal]** remove `ENABLE_HTTPS` and the `/app/ssl` mount; the service lives on an internal network. | `src/main.py`, `src/config/__init__.py`, executor mask list |
| 2.16 | Delete the now-dead tests: `test_auth_integration.py` parts that cover the key manager, `test_state_api.py` archival parts, admin tests. Keep `test_auth_basic.py`, `test_auth_disabled.py`. | `tests/integration/` |

#### 2D. Compose, restart test, decision

| # | Task | Files |
| --- | --- | --- |
| 2.17 | One-service `docker-compose.yml` like the project plan's homelab file, but with a local build and a default network so contributors can run it; `mem_limit: 1g`; healthcheck with `python -c` against `/health` (slim has no `curl`). Short `.env.example`: `API_KEY`, `LOG_LEVEL`, `MAX_EXECUTION_TIME`, `MAX_MEMORY_MB`, `FILE_STORAGE_PATH`. | `docker-compose.yml`, `.env.example` |
| 2.18 | Restart test in CI: upload a file, run code that writes `out.xlsx` and a PNG, `docker restart`, then download both and run a second exec that references the uploaded file. Record what LibreChat-relevant calls fail with memory-only state. | `tests/functional/test_restart.py` (new), `ci.yml` |
| 2.19 | Manual LibreChat end to end on a dev box: CSV upload → inline chart → downloadable `.xlsx`, then `docker compose restart`, then ask a follow-up about the same file. | checklist in PR |
| 2.20 | **Decision: memory-only vs SQLite.** If 2.18/2.19 show broken follow-ups, implement `src/core/sqlite_state.py`: a tiny key/value + hash + set store on `aiosqlite` at `/data/state.db`, exposing only the commands from F4, behind the same `state_backend` factory. **[Assumption]** about 0.5–1 day extra if needed. Record the decision in the project plan's "Still open" list. | new file if needed |
| 2.21 | Docs: trim `docs/` (drop `API_KEY_MANAGEMENT.md`, `METRICS.md`, `STATE_PERSISTENCE.md` archival parts), update `CONFIGURATION.md`, `README.md`. | `docs/`, `README.md` |

**Exit criteria:** compose has one service; LibreChat E2E passes, also after restart; isolation test proves `/data` and the network are unreachable from the sandbox; idle RAM measured and compared with the baseline.

### Phase 3 – Releases (M3, 2–4 h)

| # | Task | Files |
| --- | --- | --- |
| 3.1 | `scripts/next_version.py` (stdlib only): find the last `v*`/`X.Y.Z` tag, read commit subjects and bodies since, apply `feat`→minor, `fix`→patch, `!`/`BREAKING CHANGE`→major, `chore/ci/docs/test/refactor`→none. Print the version or nothing. Unit-tested with fixture commit lists. **[Proposal]** first release is `1.0.0`, tagged by hand once phase 2 is done. | new, `tests/unit/test_next_version.py` |
| 3.2 | `release.yml` triggers: `push` to `main`, `schedule: "17 3 * * 1"`, `workflow_dispatch` (with an input to force a patch). `concurrency: release` so a weekly run and a merge can't race. | `.github/workflows/release.yml` |
| 3.3 | Job flow on push: compute version → if none, stop → rerun tests → build → Trivy gate → push to GHCR with `X.Y.Z`, `X.Y`, `X`, `sha-<commit>` → `git tag` + GitHub Release with generated notes, SBOM attached. | `release.yml` |
| 3.4 | Weekly flow: build with `--pull --no-cache` → extract package list from the SBOM (name + version, sorted) → compare with the package list attached to the last GitHub Release → if different, publish a patch with "Base refresh" and the diff in the release notes; else exit 0. | `scripts/sbom_diff.py`, `release.yml` |
| 3.5 | Permissions: workflow default `contents: read`; release job `contents: write`, `packages: write`. Only `GITHUB_TOKEN`. | `release.yml` |
| 3.6 | Platform: **[Assumption]** `linux/amd64` only (**Q10**). Keeps the build inside the minutes budget. | `release.yml` |
| 3.7 | Verify once by hand: trigger `workflow_dispatch` on a week with a known Debian update, or temporarily point the diff at an older release. | — |

**Exit criteria:** one push produces a tagged release; one scheduled run with a base change produces a patch, one without produces nothing.

### Phase 4 – Homelab cut-over (M4, 2–3 h, Florian on the homelab)

| # | Task | Where |
| --- | --- | --- |
| 4.1 | `docker network create --internal librechat-code`; attach LibreChat's API container to it. | homelab compose |
| 4.2 | Classic PAT with `read:packages` only; `docker login ghcr.io` on the LXC. | LXC |
| 4.3 | Add the one-service compose from the project plan, pinned to `1.0.0`; set `LIBRECHAT_CODE_BASEURL=http://code-interpreter:8000` and `LIBRECHAT_CODE_API_KEY=<API_KEY>`. Run it side by side with the old stack first, switching LibreChat's URL to cut over. | homelab repo |
| 4.4 | Privilege test: try `SYS_ADMIN` + `apparmor:unconfined`; if nsjail can't create namespaces, `privileged: true`. Record what worked in the README (closes the project plan's open question 3). | LXC |
| 4.5 | Homelab Renovate: `hostRules` for `ghcr.io` with the read-only token (encrypted or via the hosted app's secrets), a `packageRule` automerging patch/minor of `librecodeinterpreter-slim`. | homelab `renovate.json` |
| 4.6 | Checks: `/health` lists only `py` and `bash`; LibreChat E2E; same after `docker compose restart`; from inside the container `python -c "import urllib.request; urllib.request.urlopen('https://example.com')"` fails. | — |
| 4.7 | After a clean week: remove old api/Redis/Garage services and volumes. Rollback = pin the previous tag. | homelab compose |

**Exit criteria:** homelab Renovate automerges a patch release from phase 3 and it deploys.

### Backlog and ongoing

- One reactivation-backlog capability per PR: add to `docker/requirements/sandbox.txt` (and apt packages if needed), add its preload line in `repl_server.py`, add one functional test that imports and uses it, and state the size delta in the PR. Suggested order: seaborn, XlsxWriter, HTML/XML parsing, PDF read/write, scipy.
- Weekly: Dependency Dashboard approvals, any red builds, `.trivyignore` review dates.

---

## 4. Suggested PR sequence

1. `chore: import upstream at 16474a4` (phase 0, direct push of the clone, the only one)
2. `chore: renovate onboarding` (Renovate's own PR)
3. `ci: minimal pinned CI`
4. `build!: slim multi-stage image on python 3.15` (1.1–1.11)
5. `feat!: python and bash only, network off` (1.12–1.17)
6. `test: prune languages, add isolation test` + `ci: build, trivy, smoke, size gates` (1.18–1.22)
7. `refactor: pluggable state backend with in-process default` (2.1–2.5)
8. `feat!: local file storage replaces s3` (2.6–2.11)
9. `feat!: single api key, remove admin, dashboard, archival, metrics` (2.12–2.16)
10. `feat!: single-service compose, restart test` (2.17–2.21)
11. `ci: release workflow with semver and weekly base refresh` (phase 3)
12. Tag `1.0.0` by hand.

Breaking-change markers before `1.0.0` don't matter for versioning since the first tag is set by hand; they document intent.

---

## 5. Open questions

| # | Question | Default if no answer |
| --- | --- | --- |
| Q1 | GitHub owner for the repo and `ghcr.io/<owner>/…` (already open in the project plan). | `FlorianEndel` |
| Q2 | Should this folder (`git/librecodeinterpreter-slim`) become the repo, with upstream cloned into it and `docs/` kept? | Yes |
| Q3 | One venv shared by the app and the sandbox, or two (`/opt/venv` for the app, `/opt/sandbox-venv` for sandbox code)? Two keeps fastapi, httpx etc. out of the sandbox's import path and lets sandbox packages move independently. | Two venvs |
| Q4 | Add `cloudpickle` and `lz4` to the starter sandbox packages? Without them, Python variables don't persist between executions (F2). | Yes |
| Q5 | Does your LibreChat use programmatic tool calling (the `/exec/programmatic` route)? If not, it can go to the backlog regardless of the M1 test, which removes about 1,500 lines. | Keep if the M1 test passes |
| Q6 | Remove the SQLite metrics service along with the dashboard? | Remove |
| Q7 | Keep `REDIS_URL` as an optional escape hatch to a real Redis, or remove the `redis` package entirely and use only fakeredis (which depends on `redis` anyway)? | Keep the escape hatch, undocumented |
| Q8 | Drop built-in HTTPS (`ENABLE_HTTPS`, `/app/ssl`)? The service is internal-only. | Drop |
| Q9 | Can you run the baseline measurements (0.8) on the homelab, or should the plan measure upstream's image in CI instead (size and CVEs only, no real idle RAM)? | You run them |
| Q10 | Is the homelab amd64 only, or does it need arm64 images too? | amd64 only |
| Q11 | Renovate `timezone` is `Europe/Berlin` in the project plan. Keep, or change to your own? | Keep |

---

## 6. Risks added by this plan

The project plan's risk table still applies. These are the additional ones from the findings above.

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Sandbox code reads other sessions' files or the state DB on `/data` | High if forgotten | Data from one chat leaks into another | tmpfs mask (2.11), `0700` root ownership, isolation test in CI (1.19) |
| Separate fakeredis clients don't share state | High if forgotten | Uploaded files "disappear" between requests | One `FakeServer` via `state_backend.py` (2.1); an integration test that uploads then lists files |
| `lz4` or another sandbox wheel lags for Python 3.15 | Medium | Build fails | 1.3 wheel check before the Dockerfile work; 3.14 fallback |
| nsjail runtime libraries differ in name on trixie | Low | Image builds but nsjail won't start | `ldd` in the build stage; the smoke test starts a sandbox |
| Orphaned files on disk after a restart with memory-only state | Medium | Volume slowly fills | Start-up orphan sweep (2.10) |
| Squash-merge titles that aren't Conventional Commits | Medium | Missed or wrong releases | Squash merges with PR title as message; **[Proposal]** a tiny CI check on PR titles using a regex in the repo (no third-party action) |
