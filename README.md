# librecodeinterpreter-slim

A slim, single-container fork of [usnavy13/LibreCodeInterpreter](https://github.com/usnavy13/LibreCodeInterpreter) for LibreChat: the same Code API (`/exec`, `/upload`, `/download`, `/files`, `/exec/programmatic`), Python and bash only, and no network in the sandbox.

Forked from upstream `main` at [`16474a4`](https://github.com/usnavy13/LibreCodeInterpreter/commit/16474a491eb8b871f2e8232e7d3b6b3c71f8b965) (16 May 2026). Apache-2.0 like upstream.

## Quick start

```bash
cp .env.example .env          # set API_KEY and/or JWT_PUBLIC_KEY
docker compose up -d
curl http://127.0.0.1:8000/health
```

In LibreChat: `LIBRECHAT_CODE_BASEURL=http://code-interpreter:8000` and JWT mode (`CODEAPI_JWT_ENABLED=true` plus a key pair); older versions use `LIBRECHAT_CODE_API_KEY=<API_KEY>`. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#librechat).

## What is different from upstream

| | Upstream | Slim |
| --- | --- | --- |
| Services | API, Redis, Garage (S3) | one container, one `/data` volume |
| Languages | 13 | Python 3.15 (numpy, pandas, polars, matplotlib, seaborn, plotnine, scipy, statsmodels, scikit-learn, openpyxl; see `docker/requirements/sandbox.txt`) and bash |
| Sandbox network | optional, via egress proxy | never |
| Auth | many keys, master key, admin dashboard | one `API_KEY` and/or LibreChat's signed JWT |
| Image | multi-GB, amd64 + arm64 | about 130 MB, amd64 |

Session and Python state live in memory; a restart looks like an expired session to LibreChat, which re-uploads its files. The full list is in [CHANGELOG.md](CHANGELOG.md).

## Docs

- [Deployment](docs/DEPLOYMENT.md) and [configuration](docs/CONFIGURATION.md)
- [Security model](docs/SECURITY.md)
- [Development and tests](docs/DEVELOPMENT.md)
- [Programmatic tool calling](docs/PROGRAMMATIC_TOOL_CALLING.md)
- Plans: [project plan](docs/Slim%20Fork%20–%20Project%20Plan.md), [implementation plan](docs/Slim%20Fork%20–%20Implementation%20Plan.md), [decisions](docs/decisions.md), [todos](docs/todo/)

## Automation

Renovate keeps dependencies, the base image digest, GitHub Actions and the LibreChat client used in tests up to date. Every pull request runs static checks, unit and integration tests, an image build with size and Trivy gates, the sandbox check, the functional suite against the compose stack (including a restart) and LibreChat's own `execute_code` tool.
