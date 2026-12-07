# Security model

## Sandbox

Every execution runs in nsjail inside a private mount namespace (`src/services/sandbox/nsjail.py`):

- No network: nsjail always gets `--iface_no_lo`, so there is not even loopback. `ENABLE_SANDBOX_NETWORK` cannot be turned on.
- Hidden paths: `/data`, `/app`, `/opt/venv`, `/var/log` and other sessions' directories are covered by empty read-only tmpfs mounts. Only the session's own directory is visible as `/mnt/data`.
- `/proc` is masked; `/tmp`, `/var/tmp` and `/run/lock` are fresh `noexec,nosuid,nodev` tmpfs mounts.
- Code runs as uid 60001 (`SANDBOX_UID`) with a minimal environment (no API key, no `REDIS_URL`), rlimits on memory, file size, open files and processes, and the sandbox venv `/opt/sandbox-venv` (packages in `docker/requirements/sandbox.txt`; none of them can reach the network).
- The image has no setuid binaries, no pip and no compilers.

`tests/functional/test_isolation.py` and `tests/smoke/sandbox_check.sh` check these properties against the built image in CI.

## API

- One API key, compared with `hmac.compare_digest`. No default or generated key; it is never logged.
- Or LibreChat's signed JWT: only EdDSA and RS256 against `JWT_PUBLIC_KEY` (no shared-secret HS256, so no algorithm confusion), with `exp`, `iss` and `aud` required. LibreChat's tokens live at most 5 minutes.
- Failed attempts are throttled per peer address. `X-Forwarded-For` is ignored because clients control it.
- Stored files: directories `0700`, files `0600`, atomic writes, keys that resolve outside `FILE_STORAGE_PATH` are rejected.
- Plain HTTP: keep the API on an internal network or put TLS in a reverse proxy.

## Supply chain

Renovate pins and updates dependencies, base image digests and action SHAs. CI fails on fixable CRITICAL/HIGH CVEs (Trivy) and on medium-or-higher bandit findings.

## Reporting

Report vulnerabilities privately through GitHub's security advisories on this repository.
