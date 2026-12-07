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
- Port bound to `127.0.0.1`. When LibreChat runs on the same Docker network, remove `ports` entirely.

## LibreChat

Put both on one internal network (`docker network create --internal librechat-code`) and set in LibreChat's `.env`:

```
LIBRECHAT_CODE_BASEURL=http://code-interpreter:8000
LIBRECHAT_CODE_API_KEY=<API_KEY>
```

LibreChat sends the key as `X-API-Key`. Older versions that put the key into the URL (`http://<key>@host`, sent as Basic auth) still work.

## Restarts

Sessions and Python state are kept in memory. After a restart LibreChat sees its sessions as expired and re-uploads input files; files on `/data` from before are removed by the orphan cleanup once they are older than `SESSION_TTL_HOURS`.

## Updating and rolling back

Renovate in the homelab repo bumps the pinned tag; roll back by pinning the previous one. See [the project plan](Slim%20Fork%20–%20Project%20Plan.md#homelab-deployment).
