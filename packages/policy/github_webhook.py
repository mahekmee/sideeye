from __future__ import annotations

import hashlib
import hmac

from packages.core.schemas import ScopeManifest
from packages.policy.gate import PolicyGate


def verify_signature(body: bytes, signature_header: str | None, secret: str) -> bool:
    """Verify GitHub webhook X-Hub-Signature-256: sha256=<hex>."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header[7:])


def parse_scope_yaml(text: str) -> ScopeManifest:
    import yaml

    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("scope must be a YAML mapping")
    # Convert flat example keys to schema names
    allow = data.get("allow") or {}
    deny = data.get("deny") or {}
    roe = data.get("rules_of_engagement") or {}
    return ScopeManifest(
        version=1,
        owner=str(data.get("owner", "")),
        created_at=data.get("created_at"),  # type: ignore[arg-type]
        expires_at=data.get("expires_at"),  # type: ignore[arg-type]
        allow_repos=list(allow.get("repos") or []),
        allow_local_paths=list(allow.get("local_paths") or []),
        deny_repos=list(deny.get("repos") or []),
        deny_paths=list(deny.get("paths") or []),
        deny_domains=list(deny.get("domains") or []),
        mode="active_sandbox" if roe.get("mode") == "active_sandbox" else "read_only",
        allow_active_tests=bool(roe.get("allow_active_tests", False)),
        allow_issue_filing=bool(roe.get("allow_issue_filing", False)),
        allow_pr_creation=bool(roe.get("allow_pr_creation", False)),
        contacts=dict(data.get("contacts") or {}),
    )


def load_scope(path: str) -> ScopeManifest:
    from pathlib import Path

    return parse_scope_yaml(Path(path).read_text(encoding="utf-8"))


def gate_for_scope(scope: ScopeManifest) -> PolicyGate:
    return PolicyGate(scope)
