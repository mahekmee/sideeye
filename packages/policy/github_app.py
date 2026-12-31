"""GitHub App intake: turn webhook events into scope-checked scan requests.

Design:
- webhooks are untrusted input (signature-verified first, then parsed defensively)
- every repo reference is checked against the scope manifest BEFORE any work
- intake only *records* scan requests as drafts; scanning/filing remains human-gated
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from packages.core.schemas import ScopeManifest
from packages.policy.gate import PolicyGate


@dataclass
class IntakeResult:
    accepted: list[str] = field(default_factory=list)  # repo full_names accepted for draft scan
    rejected: list[str] = field(default_factory=list)  # denied by scope
    errors: list[str] = field(default_factory=list)
    event: str = ""


def _repos_from_event(event: str, payload: dict[str, Any]) -> list[str]:
    repos: list[str] = []
    repo = payload.get("repository") or {}
    if isinstance(repo, dict) and repo.get("full_name"):
        repos.append(str(repo["full_name"]))
    for r in payload.get("repositories") or []:
        if isinstance(r, dict) and r.get("full_name"):
            repos.append(str(r["full_name"]))
    if event in {"push", "pull_request", "workflow_run"} and not repos and repo.get("full_name"):
        repos.append(str(repo["full_name"]))
    return repos


def handle_event(event: str, payload: dict[str, Any], scope: ScopeManifest) -> IntakeResult:
    """Process a signature-verified GitHub webhook against the scope gate."""
    result = IntakeResult(event=event)
    gate = PolicyGate(scope)

    v = gate.validate_scope()
    if not v.allowed:
        result.errors.append(f"scope invalid: {v.reason}")
        return result

    if event not in {"installation", "installation_repositories", "push", "pull_request"}:
        result.errors.append(f"event ignored: {event}")
        return result

    for full_name in _repos_from_event(event, payload):
        decision = gate.can_scan_repo(full_name)
        if decision.allowed:
            result.accepted.append(full_name)
        else:
            result.rejected.append(full_name)
    return result
