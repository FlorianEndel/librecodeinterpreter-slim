"""nsjail configuration and sandbox info dataclass.

SandboxInfo is the handle for a running sandbox. NsjailConfig builds
the CLI arguments for invoking nsjail.
"""

import shlex
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import structlog

from ...config import settings
from ...config.languages import get_user_id_for_language

# Paths hidden from sandboxed code behind an empty 1 KB tmpfs: other
# sessions' sandboxes, stored files and state (/data), the API source and
# config (/app), the API's virtualenv and logs.
HIDDEN_PATHS = (
    "/var/lib/code-interpreter/sandboxes",
    "/data",
    "/app",
    "/opt/venv",
    "/var/log",
)

# Writable scratch paths: fresh tmpfs per execution, noexec/nosuid/nodev.
SCRATCH_PATHS = ("/var/tmp", "/run/lock")

SANDBOX_PYTHON = "/opt/sandbox-venv/bin/python3"
SANDBOX_PATH = "/opt/sandbox-venv/bin:/usr/local/bin:/usr/bin:/bin"


def build_mount_wrapper(data_dir: str, nsjail_args: List[str], mask_proc: bool) -> str:
    """Shell command run under `unshare --mount` that prepares the sandbox's
    view of the filesystem and then execs nsjail.

    /mnt/data is bound to the session's sandbox dir first, then sensitive
    paths are hidden, /proc is masked (unless the language needs it) and
    /tmp plus other scratch paths become fresh noexec tmpfs mounts.
    """
    noexec = "noexec,nosuid,nodev"
    steps = [f"mount --bind {shlex.quote(data_dir)} /mnt/data"]
    steps += [f"mount -t tmpfs -o size=1k,ro tmpfs {p}" for p in HIDDEN_PATHS]
    if mask_proc:
        steps.append("mount --bind /var/lib/code-interpreter/empty_proc /proc")
    tmp_mb = settings.sandbox_tmpfs_size_mb
    steps.append(f"mount -t tmpfs -o {noexec},size={tmp_mb}m,mode=1777 tmpfs /tmp")
    steps += [
        f"mount -t tmpfs -o {noexec},size=1m,mode=1777 tmpfs {p}" for p in SCRATCH_PATHS
    ]
    nsjail_cmd = " ".join(
        shlex.quote(str(a)) for a in [settings.nsjail_binary, *nsjail_args]
    )
    return " && ".join(steps + [f"exec {nsjail_cmd}"])


logger = structlog.get_logger(__name__)


@dataclass
class SandboxInfo:
    """Represents an nsjail sandbox instance.

    This is the handle used throughout the codebase to reference a
    running execution environment.
    """

    sandbox_id: str
    sandbox_dir: Path
    data_dir: Path  # Host dir bind-mounted as /mnt/data
    language: str
    session_id: str
    created_at: datetime
    repl_mode: bool = False
    labels: Dict[str, str] = field(default_factory=dict)
    # Snapshot of (mtime_ns, size) for each mounted file basename, captured
    # right after _mount_files_to_sandbox writes the file but BEFORE user code
    # runs. Used by _detect_generated_files to distinguish "user edited a
    # mounted file in place" from "mounted file is unchanged" so iterative
    # edits to scripts get persisted as new file_ids in the current session.
    mounted_file_stats: Dict[
        str, Tuple[int, int, Optional[str], Optional[str], Optional[str]]
    ] = field(default_factory=dict)

    @property
    def id(self) -> str:
        """Compatibility property matching Container.id."""
        return self.sandbox_id


class NsjailConfig:
    """Builds nsjail CLI arguments from settings.

    Translates the application's security and resource settings into
    the corresponding nsjail command-line flags.
    """

    def __init__(self):
        pass

    def build_args(
        self,
        sandbox_dir: str,
        command: List[str],
        language: str,
        timeout: int = None,
        repl_mode: bool = False,
        env: Optional[Dict[str, str]] = None,
    ) -> List[str]:
        """Build nsjail CLI arguments.

        Args:
            sandbox_dir: Host directory to bind-mount as /mnt/data
            command: Command and arguments to execute inside the sandbox
            language: Programming language code
            timeout: Execution timeout in seconds
            repl_mode: Whether this is a REPL session (affects timeout)
            env: Environment variables to set inside the sandbox

        Returns:
            List of nsjail CLI arguments (not including "nsjail" itself)
        """
        if timeout is None:
            timeout = settings.max_execution_time

        normalized_lang = language.lower().strip()
        user_id = get_user_id_for_language(normalized_lang)

        args: List[str] = []

        # Execution mode
        args.extend(["--mode", "o"])

        # Suppress nsjail diagnostic output
        args.append("--really_quiet")

        # REPL mode: skip setsid() so stdin pipes stay connected.
        # By default nsjail calls setsid() which creates a new session
        # and detaches the child from the pipe's session, breaking stdin.
        if repl_mode:
            args.append("--skip_setsid")

        # Time limit (0 = no limit for REPL mode)
        if repl_mode:
            args.extend(["--time_limit", "0"])
        else:
            args.extend(["--time_limit", str(timeout)])

        # Per-process resource limits (rlimits)
        args.extend(
            ["--rlimit_as", "hard"]
        )  # Virtual address space (Go needs unlimited)
        args.extend(["--rlimit_fsize", "100"])  # Max file size: 100MB
        args.extend(["--rlimit_nofile", "256"])  # Max open files
        args.extend(
            ["--rlimit_nproc", "256"]
        )  # Max processes (needs headroom for REPL module imports)

        # Note: per-sandbox cgroup limits are not used because the
        # containerized environment prevents nsjail from writing to cgroup.procs.
        # Memory/CPU limits are enforced at the API container level via compose
        # deploy.resources. Per-process rlimits above provide additional
        # per-sandbox enforcement for file size, open files, and process count.

        # Namespace configuration:
        # - User namespace disabled: avoids /proc/self/gid_map write errors
        #   in the containerized environment. Security is still enforced by
        #   PID/mount/net/IPC/UTS namespaces and capability dropping.
        # - Network namespace always enabled (no network access).
        # - Mount namespace uses --no_pivotroot with --chroot / since
        #   pivot_root fails in nested container environments.
        args.append("--disable_clone_newuser")
        # Network isolation: new net namespace with no interfaces, always.
        args.append("--iface_no_lo")

        # Mount namespace: disabled for nsjail itself. The executor wraps nsjail
        # in `unshare --mount` + `mount --bind` to map sandbox_dir to /mnt/data.
        # This gives each execution its own mount namespace where /mnt/data points
        # to the correct sandbox dir (concurrent-safe).
        args.append("--disable_clone_newns")

        # Hostname
        args.extend(["--hostname", "sandbox"])

        # Security: do NOT use --keep_caps (that flag KEEPS caps).
        # By default nsjail drops all capabilities, which is what we want.
        args.append("--disable_proc")

        # Seccomp policy: block dangerous syscalls
        # - ptrace: prevents process inspection/debugging (BUG-006a)
        # - bind: was originally blocked to prevent server sockets even with
        #   network access (BUG-006c), but bash sandboxes need it for tools
        #   like LibreOffice which use AF_UNIX sockets internally for IPC.
        #   Bash has the looser sandboxing model (also gets /proc), so allow
        #   bind there. For other languages, keep blocking.
        # Using ERRNO(1) so the process gets EPERM rather than SIGSYS
        if normalized_lang == "bash":
            seccomp_policy = (
                "POLICY policy { ERRNO(1) { ptrace } } USE policy DEFAULT ALLOW"
            )
        else:
            seccomp_policy = (
                "POLICY policy { ERRNO(1) { ptrace, bind } } USE policy DEFAULT ALLOW"
            )
        args.extend(["--seccomp_string", seccomp_policy])

        # Working directory: /mnt/data (bind-mounted by the executor wrapper)
        args.extend(["--cwd", "/mnt/data"])

        # User/group
        args.extend(["--user", str(user_id)])
        args.extend(["--group", str(user_id)])

        # Environment variables
        if env:
            for key, value in env.items():
                args.extend(["--env", f"{key}={value}"])

        # Separator between nsjail args and the command
        args.append("--")

        # Append the actual command
        args.extend(command)

        return args
