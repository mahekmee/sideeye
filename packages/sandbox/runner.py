"""Sandboxed command execution for dynamic testing.

Security invariants (fail closed):
- active tests require: docker present + scope manifest with mode=active_sandbox + allow_active_tests
- container: read-only rootfs, cap-drop ALL, no-new-privileges, pids/memory/cpu limits,
  no docker.sock, network disabled by default (only if scope allows)
- target mounted read-only; workspace is ephemeral
- hard timeout; output clamped
- gVisor (runsc) runtime preferred; if unavailable, caller must explicitly opt into
  the default runc runtime (documented weaker isolation)

This module never runs commands directly on the host. Everything goes through docker.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from packages.core.redact import clamp

DEFAULT_IMAGE = "python:3.12-slim"
MAX_OUTPUT = 20_000


@dataclass(frozen=True)
class SandboxPolicy:
    timeout_seconds: int = 60
    memory: str = "512m"
    pids_limit: int = 128
    cpus: str = "1.0"
    network: bool = False  # must be justified by scope (ROE) if True
    allow_runc_fallback: bool = False  # gVisor runsc preferred; runc requires explicit opt-in


@dataclass
class SandboxResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool
    runtime: str
    docker_available: bool = True
    errors: list[str] = field(default_factory=list)


class SandboxUnavailable(RuntimeError):
    pass


def docker_available() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        proc = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def gvisor_available() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        proc = subprocess.run(
            ["docker", "info", "--format", "{{.Runtimes}}"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return proc.returncode == 0 and "runsc" in (proc.stdout or "")
    except (OSError, subprocess.TimeoutExpired):
        return False


def _pick_runtime(policy: SandboxPolicy) -> str:
    if gvisor_available():
        return "runsc"
    if policy.allow_runc_fallback:
        return "runc"
    raise SandboxUnavailable(
        "gVisor (runsc) runtime not found. Install gVisor or explicitly set allow_runc_fallback (weaker isolation)."
    )


def run_sandboxed(
    target_dir: Path,
    cmd: list[str],
    policy: SandboxPolicy,
    *,
    image: str = DEFAULT_IMAGE,
) -> SandboxResult:
    """Run `cmd` inside a locked-down container with target mounted read-only.

    Raises SandboxUnavailable if docker/gVisor prerequisites are missing.
    """
    if not docker_available():
        raise SandboxUnavailable("docker is not available/running")
    runtime = _pick_runtime(policy)
    if not cmd:
        raise ValueError("cmd must be non-empty")

    target = target_dir.resolve()
    args = [
        "docker",
        "run",
        "--rm",
        "--runtime",
        runtime,
        "--network",
        "none" if not policy.network else "bridge",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        str(policy.pids_limit),
        "--memory",
        policy.memory,
        "--cpus",
        policy.cpus,
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=64m",
        "-v",
        f"{target}:/workspace:ro",
        "-w",
        "/workspace",
        image,
        *cmd,
    ]
    try:
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            args,
            capture_output=True,
            text=True,
            timeout=policy.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as e:
        return SandboxResult(
            exit_code=-1,
            stdout=clamp(e.stdout or "", MAX_OUTPUT) if isinstance(e.stdout, str) else "",
            stderr=clamp(e.stderr or "", MAX_OUTPUT) if isinstance(e.stderr, str) else "",
            timed_out=True,
            runtime=runtime,
            errors=["timeout: container killed"],
        )
    return SandboxResult(
        exit_code=proc.returncode,
        stdout=clamp(proc.stdout or "", MAX_OUTPUT),
        stderr=clamp(proc.stderr or "", MAX_OUTPUT),
        timed_out=False,
        runtime=runtime,
    )
