# Configuration

Settings come from environment variables or `.env`. `API_KEY` or `JWT_PUBLIC_KEY` (or both) is required.

## Authentication

| Variable | Default | Notes |
| --- | --- | --- |
| `API_KEY` | none | At least 32 characters (`openssl rand -hex 32`). Never logged. |
| `JWT_PUBLIC_KEY` | none | PEM public key matching LibreChat's `CODEAPI_JWT_PRIVATE_KEY` (Ed25519 or RSA). Newlines may be written as `\n`. |
| `JWT_ISSUER` / `JWT_AUDIENCE` | `librechat` / `codeapi` | Must match LibreChat's `CODEAPI_JWT_ISSUER` / `CODEAPI_JWT_AUDIENCE`. |
| `AUTH_ENABLED` | `true` | `false` skips all checks. Only behind a network nobody else can reach. |

Startup fails unless `API_KEY` or `JWT_PUBLIC_KEY` is set. A request is let in with either:

- the key as `x-api-key: <key>`, or as Basic auth with the key as user name;
- `Authorization: Bearer <jwt>`, the short-lived token LibreChat signs in JWT mode (EdDSA or RS256; signature, `exp`, `iss` and `aud` are checked).

LibreChat 0.8.8 and later send `LIBRECHAT_CODE_API_KEY` only on file uploads, not when running code, so JWT mode is required for them (or `AUTH_ENABLED=false`) (see [DEPLOYMENT](DEPLOYMENT.md#librechat)). After 10 failed attempts within an hour a client address gets `429`.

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
| `SANDBOX_UID` | `60001` | User the sandboxed code runs as. Pick a UID no host process uses: nsjail's process limit counts that UID across the whole host. |

## Server and logging

| Variable | Default | Notes |
| --- | --- | --- |
| `API_PORT` | `8000` | Port inside the container (`PORT` in compose is the host port) |
| `LOG_LEVEL` | `INFO` | |
| `LOG_FORMAT` | `json` | `json` or `text` |
| `ENABLE_DOCS` | `true` | Serves `/docs` and `/openapi.json` without auth; set `false` if the API is reachable by others |
| `ENABLE_CORS`, `CORS_ORIGINS` | off | Not needed for LibreChat |

The full list with validation rules is in `src/config/__init__.py`.
