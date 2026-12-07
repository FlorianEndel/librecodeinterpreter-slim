# Configuration

Settings come from environment variables or `.env`. Only `API_KEY` is required.

## Authentication

| Variable | Default | Notes |
| --- | --- | --- |
| `API_KEY` | none | Required, at least 32 characters (`openssl rand -hex 32`). Startup fails without it. Never logged. |
| `AUTH_ENABLED` | `true` | `false` skips the key check. Only behind a network nobody else can reach. |

Clients send the key as `x-api-key: <key>` or as Basic auth with the key as user name. LibreChat does the latter when the key is in the URL: `LIBRECHAT_CODE_BASEURL=http://<key>@code-interpreter:8000`. After 10 failed attempts within an hour a client address gets `429`.

## Limits

| Variable | Default | Notes |
| --- | --- | --- |
| `MAX_EXECUTION_TIME` | `120` | Seconds per execution (max 300) |
| `MAX_MEMORY_MB` | `512` | Address-space limit per execution |
| `MAX_FILE_SIZE_MB` | `100` | Per uploaded file |
| `MAX_FILES_PER_SESSION` | `300` | |
| `MAX_OUTPUT_FILES` | `10` | Generated files returned per execution |
| `SANDBOX_TMPFS_SIZE_MB` | `100` | Size of the sandbox's `/tmp` |

## Sessions, files and state

| Variable | Default | Notes |
| --- | --- | --- |
| `FILE_STORAGE_PATH` | `/data/files` | Uploaded and generated files (the `/data` volume) |
| `SESSION_TTL_HOURS` | `24` | Sessions and their files expire after this |
| `ENABLE_ORPHAN_FILE_CLEANUP` | `true` | Deletes files whose session is gone (e.g. after a restart) once they are older than the TTL |
| `STATE_PERSISTENCE_ENABLED` | `true` | Python variables survive between calls of a session |
| `STATE_TTL_SECONDS` | `7200` | |

Session and state data live in memory and are lost on restart; LibreChat treats that like an expired session and re-uploads its files.

## Sandbox pool

| Variable | Default | Notes |
| --- | --- | --- |
| `SANDBOX_POOL_PY` | `1` | Pre-warmed Python REPLs |
| `SANDBOX_POOL_ENABLED` | `true` | |
| `REPL_ENABLED` | `true` | |
| `SANDBOX_UID` | `1001` | User the sandboxed code runs as |

## Server and logging

| Variable | Default | Notes |
| --- | --- | --- |
| `API_PORT` | `8000` | Port inside the container (`PORT` in compose is the host port) |
| `LOG_LEVEL` | `INFO` | |
| `LOG_FORMAT` | `json` | `json` or `text` |
| `ENABLE_DOCS` | `true` | Serves `/docs` and `/openapi.json` without auth; set `false` if the API is reachable by others |
| `ENABLE_CORS`, `CORS_ORIGINS` | off | Not needed for LibreChat |

The full list with validation rules is in `src/config/__init__.py`.
