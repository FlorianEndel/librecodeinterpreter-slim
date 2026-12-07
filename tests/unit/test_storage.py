"""Local file storage: round trips, permissions and path safety."""

import os
import stat

import pytest

from src.services.storage import LocalStorage


@pytest.fixture
def storage(tmp_path):
    return LocalStorage(str(tmp_path / "files"))


@pytest.mark.asyncio
async def test_put_get_delete(storage, tmp_path):
    key = "sessions/s1/uploads/f1"
    await storage.put(key, b"hello")
    assert await storage.get(key) == b"hello"
    path = tmp_path / "files" / key
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(path.parent).st_mode) == 0o700
    dest = tmp_path / "copy"
    await storage.copy_to(key, str(dest))
    assert dest.read_bytes() == b"hello"
    await storage.delete(key)
    await storage.delete(key)  # idempotent
    with pytest.raises(FileNotFoundError):
        await storage.get(key)


@pytest.mark.asyncio
async def test_list_and_delete_prefix(storage):
    await storage.put("sessions/a/uploads/1", b"x")
    await storage.put("sessions/a/outputs/2", b"y")
    await storage.put("sessions/b/uploads/3", b"z")
    keys = sorted(k for k, _ in await storage.list("sessions/"))
    assert keys == [
        "sessions/a/outputs/2",
        "sessions/a/uploads/1",
        "sessions/b/uploads/3",
    ]
    assert await storage.delete_prefix("sessions/a/") == 2
    assert [k for k, _ in await storage.list("sessions/")] == ["sessions/b/uploads/3"]
    assert await storage.list("sessions/none/") == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "key", ["../escape", "sessions/../../etc/passwd", "/etc/passwd", "", "."]
)
async def test_keys_cannot_escape_root(storage, key):
    with pytest.raises(ValueError):
        await storage.put(key, b"x")
