# Changelog

Releases and their notes are on the [GitHub releases page](https://github.com/FlorianEndel/librecodeinterpreter-slim/releases). Upstream's history up to the fork point is in [usnavy13/LibreCodeInterpreter](https://github.com/usnavy13/LibreCodeInterpreter/blob/16474a491eb8b871f2e8232e7d3b6b3c71f8b965/CHANGELOG.md).

## Unreleased: differences from upstream 16474a4

- One container: no Redis (state in process, optional `REDIS_URL`), no S3/Garage (files on the `/data` volume).
- Python 3.15 and bash only; sandboxes never have network access.
- One `API_KEY`; admin API, dashboard, key management, metrics, state archival and built-in HTTPS removed.
- Image on `python:3.15-slim-trixie`, about 130 MB, amd64 only.
- Security fixes: sandboxes can no longer see `/data`, `/app` or the API venv; auth failures are really throttled; no auto-generated or logged API key.
- Renovate instead of Dependabot, actions pinned by SHA, Trivy and size gates, functional and LibreChat client tests in CI.
