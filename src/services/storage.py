"""File storage on the local volume (replaces S3).

Objects keep upstream's key layout (sessions/<session>/<uploads|outputs>/<file>)
as paths below FILE_STORAGE_PATH. Keys are checked so none can escape the root.
"""

import asyncio
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple


class LocalStorage:
    def __init__(self, root: str):
        self.root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if path == self.root or self.root not in path.parents:
            raise ValueError(f"Invalid storage key: {key!r}")
        return path

    def _ensure_dir(self, path: Path) -> None:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)

    def _put(self, key: str, data: bytes) -> None:
        path = self._path(key)
        self._ensure_dir(path.parent)
        # Write to a temp file and rename, so readers never see half a file.
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def _list(self, prefix: str) -> List[Tuple[str, datetime]]:
        base = self._path(prefix.rstrip("/"))
        if not base.is_dir():
            return []
        out = []
        for p in base.rglob("*"):
            if p.is_file() and not p.name.startswith(".tmp-"):
                mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
                out.append((p.relative_to(self.root).as_posix(), mtime))
        return out

    def _delete_prefix(self, prefix: str) -> int:
        count = len(self._list(prefix))
        shutil.rmtree(self._path(prefix.rstrip("/")), ignore_errors=True)
        return count

    async def put(self, key: str, data: bytes) -> None:
        await asyncio.to_thread(self._put, key, data)

    async def get(self, key: str) -> bytes:
        """Raises FileNotFoundError when the object is missing."""
        return await asyncio.to_thread(self._path(key).read_bytes)

    async def copy_to(self, key: str, dest_path: str) -> None:
        await asyncio.to_thread(shutil.copyfile, self._path(key), dest_path)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._path(key).unlink, True)

    async def delete_prefix(self, prefix: str) -> int:
        return await asyncio.to_thread(self._delete_prefix, prefix)

    async def list(self, prefix: str) -> List[Tuple[str, datetime]]:
        """(key, last_modified) for every object below prefix."""
        return await asyncio.to_thread(self._list, prefix)
