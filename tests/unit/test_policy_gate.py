from datetime import UTC, datetime, timedelta

from packages.core.schemas import ScopeManifest
from packages.policy.gate import PolicyGate


def _scope(**overrides):
    now = datetime.now(UTC)
    base = dict(
        version=1,
        owner="tester",
        created_at=now - timedelta(minutes=1),
        expires_at=now + timedelta(days=1),
        allow_repos=["github.com/acme/app"],
        allow_local_paths=["/tmp/acme"],
        deny_repos=[],
        deny_paths=[],
        deny_domains=[],
        mode="read_only",
        allow_active_tests=False,
        allow_issue_filing=False,
        allow_pr_creation=False,
    )
    base.update(overrides)
    return ScopeManifest(**base)


def test_missing_scope_denies() -> None:
    gate = PolicyGate(None)
    d = gate.can_scan_repo("github.com/acme/app")
    assert d.allowed is False
    assert "fail closed" in d.reason


def test_expired_scope_denies() -> None:
    now = datetime.now(UTC)
    gate = PolicyGate(_scope(expires_at=now - timedelta(seconds=1)))
    assert gate.validate_scope().allowed is False


def test_repo_allow_and_deny() -> None:
    gate = PolicyGate(_scope())
    assert gate.can_scan_repo("github.com/acme/app").allowed is True
    assert gate.can_scan_repo("github.com/acme/other").allowed is False
    denied = PolicyGate(_scope(deny_repos=["github.com/acme/app"]))
    assert denied.can_scan_repo("github.com/acme/app").allowed is False


def test_issue_filing_requires_scope_permission() -> None:
    gate = PolicyGate(_scope(allow_issue_filing=False))
    assert gate.can_file_issue().allowed is False
    gate2 = PolicyGate(_scope(allow_issue_filing=True))
    assert gate2.can_file_issue().allowed is True


def test_active_tests_require_sandbox_mode() -> None:
    gate = PolicyGate(_scope(mode="read_only", allow_active_tests=True))
    assert gate.can_run_active_test().allowed is False
    gate2 = PolicyGate(_scope(mode="active_sandbox", allow_active_tests=True))
    assert gate2.can_run_active_test().allowed is True


def test_approval_gate() -> None:
    assert PolicyGate.require_approval("approve", True).allowed is False
    assert PolicyGate.require_approval("auto_own", False).allowed is False
    assert PolicyGate.require_approval("auto_own", True).allowed is True
