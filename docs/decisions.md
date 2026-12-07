# Decisions

Open questions from the implementation plan (section 5), decided on 7 Dec 2026 so work could go ahead. Florian reviews them at the end; any of them can be revisited.

| # | Question | Decision | Why |
| --- | --- | --- | --- |
| Q1 | GitHub owner | `FlorianEndel` → `ghcr.io/florianendel/librecodeinterpreter-slim` | The repo lives there. GHCR paths are lowercase. |
| Q2 | Does the local folder become the repo? | Yes. The repo has upstream's history; clone it into the folder. | Keeps upstream history for cherry-picks. |
| Q3 | One or two venvs | Two: `/opt/venv` (API), `/opt/sandbox-venv` (sandbox code) | Sandbox code can't import the API's packages, and each set updates on its own. |
| Q4 | Add `cloudpickle` and `lz4` to the sandbox | Yes | Without them, Python variables don't persist between executions. |
| Q5 | Programmatic tool calling | Keep if its tests pass with the network off | No need to remove a working LibreChat feature. |
| Q6 | SQLite metrics service | Remove | Only the removed dashboard read it. |
| Q7 | Keep `REDIS_URL` as an option | Yes, undocumented | Costs nothing: fakeredis needs the `redis` package anyway. |
| Q8 | Built-in HTTPS | Remove | The service runs on an internal-only network. |
| Q9 | Who measures the baseline | Image size and CVEs from the published upstream image; idle RAM by Florian on the homelab | The idle RAM of the real stack can only be measured there. |
| Q10 | Platforms | `linux/amd64` only | Halves build minutes; arm64 can be added later. |
| Q12 | Merge style | Merge commits, not squash | Florian's rule asks for granular commits; todo files reference their hashes, which squash or rebase would change. |
| Q11 | Renovate timezone | `Europe/Berlin` | Same offset as Vienna. |
| Q13 | State across restarts | Memory only, no SQLite | `tests/functional/test_restart.py`: after a restart old sessions look expired, stale file refs are skipped and re-uploaded files work. Less code than a SQLite store. |
| Q14 | LibreChat settings | `LIBRECHAT_CODE_BASEURL=http://code-interpreter:8000` (no `/v1`), `LIBRECHAT_CODE_API_KEY=<key>` | The API serves `/exec` etc. at the root. Current `@librechat/agents` uses node-fetch 3, which rejects keys embedded in the URL, so the key goes in `X-API-Key` ([LibreChat docs](https://www.librechat.ai/docs/configuration/tools/code_interpreter)). |
| Q15 | LibreChat integration test | `@librechat/agents`' own `execute_code` tool, no full LibreChat | A full LibreChat needs MongoDB and an LLM key in CI; the tool is the exact client code that talks to this API. |
| Q16 | GitHub plan and gates | Florian has GitHub Pro: a ruleset on `main` requires `static`, `tests`, `image`; GHCR package public; Renovate uses `platformAutomerge` | Pro allows rulesets on private repos, so GitHub itself enforces CI and merges Renovate PRs as soon as checks pass. Public package: the image holds no secrets and the homelab needs no token. |
| Q17 | LibreChat ≥ 0.8.8 sends no key on code runs | Verify LibreChat's own JWT (`CODEAPI_JWT_ENABLED`) with `JWT_PUBLIC_KEY`; keep `API_KEY` as an option | Found at the homelab cut-over: every run got 401. LibreChat signs short-lived EdDSA tokens (`iss` librechat, `aud` codeapi); checking them keeps auth on without a shared secret in LibreChat. `AUTH_ENABLED=false` would also work on the internal network but drops a layer. |

## Manual steps for Florian

Things this project's automation can't do from here:

- [ ] Create a fine-grained PAT for this repo (Contents, Pull requests, Issues, Workflows: read/write) and store it as the Actions secret `RENOVATE_TOKEN`; Renovate then runs from `.github/workflows/renovate.yml` (no Mend app).
- [ ] Repo settings → General: allow merge commits only (keeps the granular commits and the hashes in the todo files), enable "Automatically delete head branches".
- [ ] Measure idle RAM of today's stack on the homelab (`docker stats --no-stream`, api + redis + garage, after 10 min idle) and add it to `docs/baseline.md`.
