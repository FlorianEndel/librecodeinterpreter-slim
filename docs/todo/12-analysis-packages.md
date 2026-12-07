# 12 – Analysis packages in the sandbox

**Goal:** sandboxed Python has the common analysis stack: polars, seaborn, plotnine (ggplot2 grammar), scipy, statsmodels, scikit-learn and tabulate (`DataFrame.to_markdown`).
**Branch:** `feat/analysis-packages`
**Docs:** [README](../../README.md) · [SECURITY](../SECURITY.md) · [baseline](../baseline.md)
**Blocked by:** none (Florian chose the set on 2026-12-07)

## Checklist
- [ ] Pin the packages (plus pyarrow: polars needs it for `.to_pandas()`, pandas for parquet) in `docker/requirements/sandbox.txt` (Renovate's "sandbox python packages" group); pin `wrapt`, which formulaic's pre-release specifier would otherwise pull as a dev build
- [ ] Sandbox check and functional test import every package; a plotnine and a polars run work in the sandbox
- [ ] Docs: package list in README and SECURITY; size in baseline
- [ ] Not preloaded in the warm REPL, so idle RAM stays the same

## Done when
- CI is green, including the size gate; release published.
