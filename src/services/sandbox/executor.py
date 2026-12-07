"""Command execution in nsjail sandboxes.

Uses asyncio subprocess to invoke nsjail for isolated code execution.
"""

import asyncio
import os
import re
import signal
from typing import Dict, Optional, Tuple

import structlog

from ...config import settings
from .nsjail import SANDBOX_PATH, NsjailConfig, SandboxInfo, build_mount_wrapper

logger = structlog.get_logger(__name__)


class SandboxExecutor:
    """Handles command execution inside nsjail sandboxes.

    Spawns an nsjail subprocess for each command execution.
    """

    def __init__(self, nsjail_config: NsjailConfig):
        """Initialize executor with nsjail config.

        Args:
            nsjail_config: Configuration for building nsjail arguments
        """
        self._nsjail_config = nsjail_config

    async def execute_command(
        self,
        sandbox_info: SandboxInfo,
        command: str,
        timeout: int = None,
        language: Optional[str] = None,
        stdin_payload: Optional[str] = None,
    ) -> Tuple[int, str, str]:
        """Execute a command in the sandbox via nsjail.

        Args:
            sandbox_info: Sandbox to execute in
            command: Command string to execute
            timeout: Maximum execution time in seconds
            language: Programming language code
            stdin_payload: Optional stdin data

        Returns:
            Tuple of (exit_code, stdout, stderr)
        """
        if timeout is None:
            timeout = settings.max_execution_time

        # Build sanitized environment
        sanitized_env = self._build_sanitized_env(language)

        # Wrap the command in a shell for consistent behavior
        # Use absolute path since nsjail uses execve (no PATH search)
        shell_command = ["/bin/sh", "-c", command]

        nsjail_args = self._nsjail_config.build_args(
            sandbox_dir=str(sandbox_info.data_dir),
            command=shell_command,
            language=sandbox_info.language,
            timeout=timeout,
            env=sanitized_env,
        )

        try:
            # Wrap nsjail in unshare+mount to bind sandbox_dir to /mnt/data.
            # This gives each execution its own mount namespace so /mnt/data
            # resolves to the correct sandbox dir (concurrent-safe).
            # /proc stays visible only for bash (tools that need it); nsjail
            # still gives every sandbox its own PID namespace.
            lang = sandbox_info.language.lower().strip()
            wrapper_cmd = build_mount_wrapper(
                str(sandbox_info.data_dir), nsjail_args, mask_proc=lang != "bash"
            )

            # Create subprocess via unshare --mount for per-process mount namespace
            proc = await asyncio.create_subprocess_exec(
                "unshare",
                "--mount",
                "--",
                "/bin/sh",
                "-c",
                wrapper_cmd,
                stdin=asyncio.subprocess.PIPE if stdin_payload else None,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,  # New process group for clean cleanup
            )

            # Communicate with timeout
            stdin_data = stdin_payload.encode("utf-8") if stdin_payload else None
            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    proc.communicate(input=stdin_data),
                    timeout=timeout + 5,  # Grace period beyond nsjail's own limit
                )
            except asyncio.TimeoutError:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    proc.kill()
                await proc.wait()
                logger.warning(
                    "Sandbox execution timed out",
                    sandbox_id=sandbox_info.sandbox_id[:12],
                    timeout=timeout,
                )
                return 124, "", f"Execution timed out after {timeout} seconds"

            # Sanitize output
            stdout = self._sanitize_output(stdout_bytes) if stdout_bytes else ""
            stderr = self._sanitize_output(stderr_bytes) if stderr_bytes else ""

            return proc.returncode or 0, stdout, stderr

        except Exception as e:
            logger.error(
                "Sandbox execution failed",
                sandbox_id=sandbox_info.sandbox_id[:12],
                error=str(e),
            )
            return 1, "", f"Execution failed: {str(e)}"

    def _build_sanitized_env(self, language: Optional[str]) -> Dict[str, str]:
        """Build the environment for sandboxed code (nothing from the API leaks in)."""
        env_whitelist: Dict[str, str] = {
            "PATH": SANDBOX_PATH,
            "HOME": "/tmp",
            "TMPDIR": "/tmp",
        }
        if (language or "").lower().strip() in {"py", "python"}:
            env_whitelist.update(
                {
                    "PYTHONUNBUFFERED": "1",
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTHONPATH": "/mnt/data",
                    "MPLCONFIGDIR": "/tmp/mplconfig",
                    "XDG_CACHE_HOME": "/tmp/.cache",
                    "MPLBACKEND": "Agg",
                }
            )
        return env_whitelist

    def _escape_env_value(self, value: str) -> str:
        """Escape env var values for shell."""
        try:
            safe = str(value).replace("'", "'\\''")
            return f"'{safe}'"
        except Exception:
            return "''"

    def _sanitize_output(self, output: bytes) -> str:
        """Sanitize command output for security."""
        try:
            output_str = output.decode("utf-8", errors="replace")

            max_output_size = 1024 * 1024  # 1MB limit
            if len(output_str) > max_output_size:
                output_str = (
                    output_str[:max_output_size]
                    + "\n[Output truncated - size limit exceeded]"
                )

            output_str = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", output_str)
            return output_str

        except Exception as e:
            logger.error(f"Failed to sanitize output: {e}")
            return "[Output sanitization failed]"
