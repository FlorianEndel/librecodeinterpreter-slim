# Deployment

## Compose

```bash
cp .env.example .env   # set API_KEY
docker compose up -d
curl http://127.0.0.1:8000/health
```

The image is `ghcr.io/florianendel/librecodeinterpreter-slim` (amd64). Pin a release tag such as `1.2.3` in production; `IMAGE=... docker compose up -d` overrides it.

What the compose file sets and why:

- `cap_add: [SYS_ADMIN]` and `apparmor:unconfined`: nsjail needs them to create namespaces and mounts. No `NET_ADMIN`: sandboxes have no network at all.
- `no-new-privileges`, `read_only`, `mem_limit`, `pids_limit`: limit what a compromised process could do.
- `/data` volume: files. `/var/lib/code-interpreter/sandboxes` volume: per-session scratch.
- Sandboxed code runs as UID 60001. nsjail limits processes per UID across the whole host, so on a shared host make sure no other container or user runs as that UID (`ps -eo uid | grep -c 60001`); otherwise set another `SANDBOX_UID`. If sandboxes can't start, `/health` returns 503 after a few tries.
- Port bound to `127.0.0.1`. When LibreChat runs on the same Docker network, remove `ports` entirely.

## LibreChat

Put both on one internal network (`docker network create --internal librechat-code`).

LibreChat 0.8.8 and later authenticate code runs only with a JWT they sign themselves, so JWT mode is required for them: with only `LIBRECHAT_CODE_API_KEY` every code run fails with "Code execution is not authorized". Create a key pair once:

```bash
openssl genpkey -algorithm ed25519 -out codeapi.pem                 # private, LibreChat only
openssl pkey -in codeapi.pem -pubout | awk '{printf "%s\\n", $0}'  # public, one line
```

LibreChat's `.env`:

```
LIBRECHAT_CODE_BASEURL=http://code-interpreter:8000
CODEAPI_JWT_ENABLED=true
CODEAPI_JWT_PRIVATE_KEY_BASE64=<base64 -w0 codeapi.pem>
```

This service's `.env` (quoted, so the `\n` escapes stay as they are):

```
JWT_PUBLIC_KEY='-----BEGIN PUBLIC KEY-----\nMCow...\n-----END PUBLIC KEY-----\n'
API_KEY=<optional, for curl and older clients>
```

Older LibreChat versions send `LIBRECHAT_CODE_API_KEY=<API_KEY>` as `X-API-Key`, or as Basic auth when the key is in the URL; both still work.

## Restarts

Sessions and Python state are kept in memory. After a restart LibreChat sees its sessions as expired and re-uploads input files; files on `/data` from before are removed by the orphan cleanup once they are older than `SESSION_TTL_HOURS`.

## Homelab: updates and rollback

Pin a version in the homelab compose (`image: ghcr.io/florianendel/librecodeinterpreter-slim:1.0.0`) and let the homelab repo's Renovate move it. The GHCR package is public, so neither Docker nor Renovate needs a token. Rule for the homelab repo's Renovate config:

```json
{
  "packageRules": [
    {
      "matchDatasources": ["docker"],
      "matchPackageNames": ["ghcr.io/florianendel/librecodeinterpreter-slim"],
      "matchUpdateTypes": ["minor", "patch"],
      "automerge": true
    }
  ]
}
```

Majors stay manual. Roll back by pinning the previous version. Cut-over steps: [todo 09](todo/09-homelab-cutover.md) and [the project plan](Slim%20Fork%20–%20Project%20Plan.md#homelab-deployment).

## Releases

`release.yml` publishes `ghcr.io/florianendel/librecodeinterpreter-slim` with tags `X.Y.Z`, `X.Y`, `X`, `latest` and `sha-<commit>`:

- On every push to `main`, if the commits since the last tag include a `feat` (minor), `fix` (patch) or breaking change (major).
- Every Monday at 03:17 UTC, after a rebuild without cache, if the image's package list (`packages.txt` on each GitHub release) changed. That is a patch release called a base refresh.
- Manually via "Run workflow", which behaves like the weekly run.

Each release reruns the tests, the sandbox check and the Trivy gate before anything is pushed.
