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
    code = "import numpy, pandas, matplotlib, openpyxl; print('PKG-OK')"
    data = await _run(async_client, auth_headers, "py", code, unique_entity_id)
    assert "PKG-OK" in data["stdout"], data
