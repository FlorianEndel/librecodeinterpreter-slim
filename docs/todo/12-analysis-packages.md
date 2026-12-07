# 12 – Analysis packages in the sandbox

**Goal:** sandboxed Python has the common analysis stack: polars, seaborn, plotnine (ggplot2 grammar), scipy, statsmodels, scikit-learn and tabulate (`DataFrame.to_markdown`).
**Branch:** `feat/analysis-packages`
**Docs:** [README](../../README.md) · [SECURITY](../SECURITY.md) · [baseline](../baseline.md)
**Blocked by:** none (Florian chose the set on 2026-12-07)

## Checklist
- [x] Pin the packages (plus pyarrow: polars needs it for `.to_pandas()`, pandas for parquet) in `docker/requirements/sandbox.txt` (Renovate's "sandbox python packages" group); pin `wrapt`, which formulaic's pre-release specifier would otherwise pull as a dev build (8965e1a)
- [x] Sandbox check and functional test import every package; a plotnine and a polars run work in the sandbox (62330db)
- [x] Docs: package list in README and SECURITY (c2261b7)
- [x] Image size from CI in baseline: 293 MB, budget 500 MB (14777ab)
- [x] Not preloaded in the warm REPL, so idle RAM stays the same (8965e1a)

## Done when
- CI is green, including the size gate; release published.
