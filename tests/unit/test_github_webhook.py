import hashlib
import hmac

from packages.policy.gate import PolicyGate
from packages.policy.github_webhook import parse_scope_yaml, verify_signature


def test_webhook_signature_valid() -> None:
    secret = "shhh"
    body = b'{"action":"created"}'
    sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_signature(body, sig, secret) is True


def test_webhook_signature_invalid() -> None:
    body = b'{"action":"created"}'
    assert verify_signature(body, "sha256=deadbeef", "shhh") is False
    assert verify_signature(body, None, "shhh") is False
    assert verify_signature(body, "sha1=abc", "shhh") is False


SCOPE = """
version: 1
owner: tester
created_at: "2026-01-01T00:00:00Z"
expires_at: "2099-01-01T00:00:00Z"
allow:
  repos: ["github.com/acme/app"]
  local_paths: ["/tmp/acme"]
deny:
  repos: []
  paths: []
  domains: []
rules_of_engagement:
  mode: read_only
  allow_active_tests: false
  allow_issue_filing: true
contacts:
  security_owner: t@example.com
"""


def test_parse_scope_and_gate() -> None:
    scope = parse_scope_yaml(SCOPE)
    gate = PolicyGate(scope)
    assert gate.validate_scope().allowed is True
    assert gate.can_scan_repo("github.com/acme/app").allowed is True
    assert gate.can_scan_repo("github.com/other/repo").allowed is False
    assert gate.can_file_issue().allowed is True
    assert gate.can_run_active_test().allowed is False  # mode=read_only
