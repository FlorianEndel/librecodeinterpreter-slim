# 02 – Python and bash only, network off

**Goal:** code supports only `py` and `bash`, sandbox uses the venv, egress code removed.
**Milestone:** M1 · **Branch:** `feat/py-bash-no-network`
**Docs:** [Implementation plan, 1C](../Slim%20Fork%20–%20Implementation%20Plan.md#1c-code) · findings F5, F6
**Blocked by:** 01, Q5 (programmatic tool calling)

## Checklist
- [x] `languages.py`: keep `py`, `bash`; trim `_LANGUAGE_BIND_MOUNTS` and per-language env (1.12) (2e36084, daeb7b1)
- [x] Sandbox `PATH` points at the sandbox venv; same for REPL pool and `ptc_server.py` (1.13) (daeb7b1, 502cc53)
- [x] Trim REPL preload list to starter packages (1.14) (898e3b3)
- [x] `ENABLE_SANDBOX_NETWORK=false` fixed; delete `egress_proxy.py`, `egress_firewall.py`, iptables cleanup, skill-deps (1.15) (cca901b)
- [x] Defaults: `SANDBOX_POOL_PY=1`, one uvicorn worker (1.16) (both were already upstream's defaults)
- [x] Run `test_ptc.py` offline; kept, it passes against the container in CI (1.17) (626bc5c, 9375bad)

## Done when
- `/health` lists only `py` and `bash`; numpy/pandas/matplotlib/openpyxl import inside a sandbox.
