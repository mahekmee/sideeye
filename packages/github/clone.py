"""Clone a GitHub repo using a short-lived installation token without leaking it.

Token handling:
- token is passed to git via env-scoped config (http.<url>.extraheader), NOT in argv/URL
- GIT_TERMINAL_PROMPT=0 so git never blocks on credentials
- clone errors are redacted + clamped before being surfaced
"""

from __future__ import annotations

import base64
import os
import re
import shutil
import subprocess
from pathlib import Path

from packages.core.redact import clamp, redact

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class CloneError(RuntimeError):
    pass


def _auth_env(token: str) -> dict[str, str]:
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    env = os.environ.copy()
    env.update(
        {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
            "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {basic}",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "echo",
        }
    )
    return env


def clone_repo(
    repo_full_name: str,
    dest: Path,
    token: str,
    *,
    ref: str | None = None,
    timeout_seconds: int = 120,
) -> Path:
    """Shallow-clone `owner/name` into `dest/repo`. Returns the checkout path."""
    if not REPO_RE.match(repo_full_name) or ".." in repo_full_name:
        raise ValueError("invalid repo full name")
    git = shutil.which("git")
    if not git:
        raise CloneError("git binary not found")
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    work = dest / "repo"
    if work.exists():
        raise ValueError("clone target already exists")

    cmd = [git, "clone", "--depth", "1", "--single-branch", "--no-tags"]
    if ref:
        if not re.fullmatch(r"[A-Za-z0-9._/\-]+", ref) or ".." in ref:
            raise ValueError("invalid ref")
        cmd += ["--branch", ref]
    cmd += [f"https://github.com/{repo_full_name}.git", str(work)]

    try:
        proc = subprocess.run(  # noqa: S603 - fixed argv, token not in argv
            cmd,
            env=_auth_env(token),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as e:
        raise CloneError("git clone timed out") from e
    if proc.returncode != 0:
        raise CloneError(f"git clone failed: {clamp(redact((proc.stderr or '').strip()), 400)}")
    return work
