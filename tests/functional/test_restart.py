"""Container restart: state is in memory, so a restart behaves like an
expired session. Files written before it stay on the volume, the API comes
back healthy, and a client that re-uploads (as LibreChat does) carries on.

Runs only when RESTART_CMD is set, e.g. RESTART_CMD="docker compose restart".
"""

import os
import shlex
import subprocess
import time

import httpx
import pytest

RESTART_CMD = os.environ.get("RESTART_CMD")
pytestmark = pytest.mark.skipif(not RESTART_CMD, reason="RESTART_CMD not set")


def _wait_healthy(api_base: str, timeout: float = 90) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{api_base}/health", timeout=3).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(2)
    pytest.fail("API did not come back after restart")


def _upload(api_base, api_key, content: bytes) -> dict:
    r = httpx.post(
        f"{api_base}/upload",
        headers={"x-api-key": api_key},
        files={"file": ("data.csv", content, "text/csv")},
        data={"entity_id": "restart-test"},
        timeout=30,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    f = body["files"][0]
    return {"session_id": body["session_id"], "id": f["fileId"], "name": f["filename"]}


def _exec(api_base, api_key, code: str, files: list) -> dict:
    r = httpx.post(
        f"{api_base}/exec",
        headers={"x-api-key": api_key},
        json={"lang": "py", "code": code, "files": files},
        timeout=90,
    )
    assert r.status_code == 200, r.text
    return r.json()


def test_restart_behaves_like_expired_session(api_base, api_key):
    read = "print(open('/mnt/data/data.csv').read().strip())"
    before = _upload(api_base, api_key, b"a,b\n1,2\n")
    assert "1,2" in _exec(api_base, api_key, read, [before])["stdout"]

    subprocess.run(shlex.split(RESTART_CMD), check=True)  # noqa: S603
    _wait_healthy(api_base)

    # The old session is gone, which tells LibreChat to re-upload.
    r = httpx.get(
        f"{api_base}/files/{before['session_id']}",
        headers={"x-api-key": api_key},
        timeout=10,
    )
    assert r.status_code == 200 and r.json() == []

    # A stale file reference doesn't break execution ...
    stale = _exec(api_base, api_key, "print('still works')", [before])
    assert "still works" in stale["stdout"]

    # ... and the re-uploaded file is used.
    after = _upload(api_base, api_key, b"a,b\n3,4\n")
    assert "3,4" in _exec(api_base, api_key, read, [after])["stdout"]
