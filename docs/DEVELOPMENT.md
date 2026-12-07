# Development

```bash
python3.15 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q tests/unit tests/integration    # no Docker needed
black src tests && flake8 src && mypy src && bandit -q -r src -s B104,B108 --severity-level medium
```

## Against a running container

```bash
docker build -t librecodeinterpreter-slim:dev .
printf 'API_KEY=%s\n' "$(openssl rand -hex 32)" > .env
IMAGE=librecodeinterpreter-slim:dev docker compose up -d --wait
set -a; . ./.env; set +a
API_BASE=http://127.0.0.1:8000 RESTART_CMD="docker compose restart" pytest -q tests/functional
(cd tests/librechat && npm ci && API_BASE=http://127.0.0.1:8000 node exec.mjs)
```

## Tests

| Folder | What | Needs |
| --- | --- | --- |
| `tests/unit`, `tests/integration` | Services and the HTTP API in-process, incl. LibreChat contract tests | Python |
| `tests/functional` | Live API: exec, files, isolation, programmatic tool calling, restart | Running container |
| `tests/librechat` | LibreChat's own `execute_code` tool (`@librechat/agents`) against the API | Running container, Node |
| `tests/smoke/sandbox_check.sh` | nsjail inside the image: packages, no network, bash | Built image |

CI (`.github/workflows/ci.yml`) runs all of them on every pull request, plus the image size and Trivy gates.

## Workflow

One todo file per feature branch in `docs/todo/`, granular commits, merge commits into `main`. Finished todo files move to `docs/done/`.
