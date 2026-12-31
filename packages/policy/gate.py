"""Fail-closed policy gate.

This is the hard guardrail layer. LLMs do not decide scope or permissions.
If policy is missing, ambiguous, or denies -> action does not happen.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path

from packages.core.schemas import ScopeManifest


def _norm_repo(repo: str) -> str:
    """Normalize repo identifiers so `github.com/acme/app` == `acme/app` == URL form."""
    r = repo.strip().lower().rstrip("/")
    for prefix in ("https://", "http://", "github.com/", "www.github.com/"):
        if r.startswith(prefix):
            r = r[len(prefix) :]
    return r


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str
    checks: list[str] = field(default_factory=list)


class PolicyGate:
    def __init__(self, scope: ScopeManifest | None = None) -> None:
        self.scope = scope

    def _deny(self, reason: str, checks: list[str] | None = None) -> PolicyDecision:
        return PolicyDecision(False, reason, checks or [])

    def _allow(self, reason: str, checks: list[str] | None = None) -> PolicyDecision:
        return PolicyDecision(True, reason, checks or [])

    def validate_scope(self) -> PolicyDecision:
        if self.scope is None:
            return self._deny("no scope manifest loaded (fail closed)")
        now = datetime.now(UTC)
        if self.scope.expires_at <= now:
            return self._deny(f"scope expired at {self.scope.expires_at.isoformat()}")
        if self.scope.created_at > self.scope.expires_at:
            return self._deny("scope created_at is after expires_at")
        if not self.scope.allow_repos and not self.scope.allow_local_paths:
            return self._deny("scope has no allowed targets")
        # deny overrides allow: deny lists are checked at action time too
        return self._allow("scope manifest is structurally valid", ["expiry", "targets_present"])

    def can_scan_local_path(self, path: str) -> PolicyDecision:
        v = self.validate_scope()
        if not v.allowed:
            return v
        assert self.scope is not None
        resolved = str(Path(path).resolve())
        for denied in self.scope.deny_paths:
            if fnmatch(resolved, denied) or fnmatch(path, denied):
                return self._deny(f"path denied by rule: {denied}")
        for allowed in self.scope.allow_local_paths:
            allowed_resolved = str(Path(allowed).resolve())
            if (
                resolved == allowed_resolved
                or resolved.startswith(allowed_resolved + "\\")
                or resolved.startswith(allowed_resolved + "/")
            ):
                return self._allow("local path is in scope", [f"matched:{allowed}"])
        return self._deny("local path is not in allow_local_paths (fail closed)")

    def can_scan_repo(self, repo: str) -> PolicyDecision:
        v = self.validate_scope()
        if not v.allowed:
            return v
        assert self.scope is not None
        normalized = _norm_repo(repo)
        if normalized in {_norm_repo(d) for d in self.scope.deny_repos}:
            return self._deny("repo explicitly denied")
        if normalized in {_norm_repo(a) for a in self.scope.allow_repos}:
            return self._allow("repo is in allow_repos", [f"matched:{normalized}"])
        return self._deny("repo is not in allow_repos (no wildcard expansion)")

    def can_file_issue(self) -> PolicyDecision:
        v = self.validate_scope()
        if not v.allowed:
            return v
        assert self.scope is not None
        if self.scope.mode != "read_only" and not self.scope.allow_issue_filing:
            return self._deny("issue filing not enabled in scope")
        if not self.scope.allow_issue_filing:
            return self._deny("issue filing disabled by scope (approve-before-file default)")
        return self._allow("issue filing allowed by scope")

    def can_run_active_test(self) -> PolicyDecision:
        v = self.validate_scope()
        if not v.allowed:
            return v
        assert self.scope is not None
        if self.scope.mode != "active_sandbox":
            return self._deny("active tests require mode=active_sandbox")
        if not self.scope.allow_active_tests:
            return self._deny("active tests disabled by scope")
        return self._allow("active sandbox tests allowed by scope")

    @staticmethod
    def require_approval(autonomy: str, target_owned: bool) -> PolicyDecision:
        if autonomy == "suggest":
            return PolicyDecision(False, "autonomy=suggest: draft only, no filing")
        if autonomy == "approve":
            return PolicyDecision(False, "autonomy=approve: human approval required before filing")
        if autonomy == "auto_own" and target_owned:
            return PolicyDecision(True, "autonomy=auto_own and target is owned")
        if autonomy == "auto_own":
            return PolicyDecision(False, "autonomy=auto_own but target ownership not proven")
        return PolicyDecision(False, f"unknown autonomy mode: {autonomy} (fail closed)")
