#!/usr/bin/env python3
"""Print the next SemVer from Conventional Commits since the last X.Y.Z tag.

feat -> minor, fix -> patch, `!` or BREAKING CHANGE -> major, others -> none.
Prints nothing when no release is due. --patch forces at least a patch
(weekly base refresh). Without any tag the first release is 1.0.0.
"""

import re
import subprocess
import sys

HEADER = re.compile(r"^(\w+)(?:\([^)]*\))?(!)?:")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def bump(last: str | None, messages: list[str], force_patch: bool = False) -> str:
    if last is None:
        return "1.0.0"
    level = 1 if force_patch else 0  # 0 none, 1 patch, 2 minor, 3 major
    for msg in messages:
        m = HEADER.match(msg)
        if not m:
            continue
        if m.group(2) or "BREAKING CHANGE" in msg:
            level = 3
        elif m.group(1) == "feat":
            level = max(level, 2)
        elif m.group(1) == "fix":
            level = max(level, 1)
    if level == 0:
        return ""
    major, minor, patch = map(int, last.split("."))
    if level == 3:
        return f"{major + 1}.0.0"
    if level == 2:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def main() -> None:
    tags = git("tag", "--list", "[0-9]*.[0-9]*.[0-9]*", "--sort=-v:refname").split()
    last = tags[0] if tags else None
    log = git("log", "--format=%B%x00", f"{last}..HEAD") if last else ""
    messages = [m.strip() for m in log.split("\0") if m.strip()]
    print(bump(last, messages, "--patch" in sys.argv[1:]))


if __name__ == "__main__":
    main()
