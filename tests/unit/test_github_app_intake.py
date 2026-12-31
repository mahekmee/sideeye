from datetime import UTC, datetime, timedelta

from packages.core.schemas import ScopeManifest
from packages.policy.github_app import handle_event


def _scope(**ov):
    now = datetime.now(UTC)
    base = dict(
        version=1,
        owner="tester",
        created_at=now - timedelta(minutes=1),
        expires_at=now + timedelta(days=1),
        allow_repos=["github.com/acme/app", "github.com/acme/other"],
        allow_local_paths=[],
        deny_repos=["github.com/acme/other"],
        deny_paths=[],
        deny_domains=[],
        mode="read_only",
        allow_active_tests=False,
        allow_issue_filing=False,
        allow_pr_creation=False,
    )
    base.update(ov)
    return ScopeManifest(**base)


def test_install_event_scoped() -> None:
    payload = {"repositories": [{"full_name": "acme/app"}, {"full_name": "evil/other"}]}
    res = handle_event("installation", payload, _scope())
    assert res.accepted == ["acme/app"]
    assert res.rejected == ["evil/other"]


def test_deny_overrides_allow() -> None:
    payload = {"repository": {"full_name": "acme/other"}}
    res = handle_event("push", payload, _scope())
    assert res.accepted == []
    assert res.rejected == ["acme/other"]


def test_unknown_event_ignored() -> None:
    res = handle_event("issues", {"repository": {"full_name": "acme/app"}}, _scope())
    assert res.accepted == []
    assert any("ignored" in e for e in res.errors)


def test_invalid_scope_rejects_everything() -> None:
    expired = _scope(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    res = handle_event("push", {"repository": {"full_name": "acme/app"}}, expired)
    assert res.accepted == []
    assert res.errors
