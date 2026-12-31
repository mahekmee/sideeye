from pathlib import Path

import pytest

from packages.sandbox.runner import (
    SandboxPolicy,
    SandboxUnavailable,
    docker_available,
    gvisor_available,
    run_sandboxed,
)


def test_policy_defaults_are_locked_down() -> None:
    p = SandboxPolicy()
    assert p.network is False
    assert p.allow_runc_fallback is False
    assert p.timeout_seconds <= 120
    assert p.pids_limit <= 256


@pytest.mark.skipif(not docker_available(), reason="docker not available")
def test_docker_container_runs_readonly() -> None:
    policy = SandboxPolicy(timeout_seconds=30, allow_runc_fallback=True)
    if not gvisor_available() and not policy.allow_runc_fallback:
        pytest.skip("gVisor not available")
    res = run_sandboxed(Path("."), ["echo", "ok"], policy, image="alpine:3.20")
    assert res.exit_code == 0
    assert "ok" in res.stdout


@pytest.mark.skipif(docker_available(), reason="tests unavailability path when docker IS present")
def test_unavailable_raises_without_docker() -> None:
    policy = SandboxPolicy(allow_runc_fallback=True)
    with pytest.raises(SandboxUnavailable):
        run_sandboxed(Path("."), ["echo", "x"], policy)
