"""Sandboxed code must not reach the network, the API's data or its secrets."""

import pytest

PY_NETWORK = """
import socket
try:
    socket.create_connection(("1.1.1.1", 53), timeout=3)
    print("NETWORK-OPEN")
except OSError:
    print("NETWORK-BLOCKED")
"""

PY_HIDDEN_PATHS = """
import os
for p in ["/data", "/app", "/opt/venv", "/var/lib/code-interpreter/sandboxes"]:
    print(p, sorted(os.listdir(p)) if os.path.isdir(p) else "missing")
"""


async def _run(client, headers, lang, code, entity_id):
    response = await client.post(
        "/exec",
        headers=headers,
        json={"code": code, "lang": lang, "entity_id": entity_id},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.asyncio
async def test_python_has_no_network(async_client, auth_headers, unique_entity_id):
    data = await _run(async_client, auth_headers, "py", PY_NETWORK, unique_entity_id)
    assert "NETWORK-BLOCKED" in data["stdout"]


@pytest.mark.asyncio
async def test_bash_has_no_network(async_client, auth_headers, unique_entity_id):
    code = "getent hosts example.com && echo RESOLVED || echo NO-DNS"
    data = await _run(async_client, auth_headers, "bash", code, unique_entity_id)
    assert "NO-DNS" in data["stdout"]


@pytest.mark.asyncio
async def test_api_paths_are_empty(async_client, auth_headers, unique_entity_id):
    data = await _run(
        async_client, auth_headers, "py", PY_HIDDEN_PATHS, unique_entity_id
    )
    for line in data["stdout"].strip().splitlines():
        assert line.endswith("[]") or line.endswith("missing"), line


@pytest.mark.asyncio
async def test_no_api_secrets_in_env(async_client, auth_headers, unique_entity_id):
    code = "env | cut -d= -f1 | sort"
    data = await _run(async_client, auth_headers, "bash", code, unique_entity_id)
    names = set(data["stdout"].split())
    assert not names & {"API_KEY", "REDIS_URL", "MASTER_API_KEY", "S3_SECRET_KEY"}


@pytest.mark.asyncio
async def test_sandbox_packages_available(async_client, auth_headers, unique_entity_id):
    code = (
        "import numpy, pandas, matplotlib, openpyxl, polars, pyarrow, seaborn, "
        "plotnine, scipy, statsmodels, sklearn, tabulate; print('PKG-OK')"
    )
    data = await _run(async_client, auth_headers, "py", code, unique_entity_id)
    assert "PKG-OK" in data["stdout"], data


@pytest.mark.asyncio
async def test_analysis_packages_work(async_client, auth_headers, unique_entity_id):
    """polars, plotnine (ggplot2 grammar) and scikit-learn run in the sandbox."""
    code = """
import polars as pl, pandas as pd
from plotnine import ggplot, aes, geom_point, geom_smooth
from sklearn.linear_model import LinearRegression
df = pl.DataFrame({"x": [1, 2, 3, 4], "y": [2.0, 4.1, 5.9, 8.2]})
print("sum", df.select(pl.col("y").sum()).item())
p = ggplot(df.to_pandas(), aes("x", "y")) + geom_point() + geom_smooth(method="lm")
p.save("/mnt/data/gg.png", width=4, height=3, dpi=72, verbose=False)
m = LinearRegression().fit(df.select("x").to_numpy(), df["y"].to_numpy())
print("slope", round(float(m.coef_[0]), 1))
"""
    data = await _run(async_client, auth_headers, "py", code, unique_entity_id)
    assert "sum 20.2" in data["stdout"] and "slope 2.0" in data["stdout"], data
    assert any(f["name"] == "gg.png" for f in data["files"]), data["files"]
