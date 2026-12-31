"""Versioned contracts for sideeye.

These models are the boundary between agents, scanners, reporters, and storage.
Treat them as public API: breaking changes require a schema version bump + migration.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


def _now() -> datetime:
    return datetime.now(UTC)


def _id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class Severity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class Confidence(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class VerificationStatus(str, Enum):
    draft = "draft"  # found, not verified
    confirmed = "confirmed"  # evidence/repro supports it
    false_positive = "false_positive"
    needs_review = "needs_review"  # verifier uncertain; human decides


class FindingStatus(str, Enum):
    draft = "draft"
    approved = "approved"  # human approved for filing
    filed = "filed"
    fixed = "fixed"
    ignored = "ignored"


class Location(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repo: str
    path: str
    line: int | None = None
    end_line: int | None = None
    commit: str | None = None
    url: str | None = None


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["scanner_output", "code_snippet", "command", "llm_reasoning", "url"]
    summary: str
    data: dict[str, Any] = Field(default_factory=dict)
    redacted: bool = True
    artifact_hash: str | None = None


class Finding(BaseModel):
    """A single security finding. Schema v1."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    id: str = Field(default_factory=lambda: _id("fnd"))
    run_id: str
    fingerprint: str = ""  # stable dedup key; set by normalizer
    title: str
    description: str
    severity: Severity
    confidence: Confidence
    category: str  # e.g. sqli, secrets, prompt-injection, dep-vuln
    cwe: str | None = None
    owasp: str | None = None
    location: Location
    evidence: list[Evidence] = Field(default_factory=list)
    remediation: str = ""
    references: list[str] = Field(default_factory=list)
    source: str  # scanner/agent name
    verification: VerificationStatus = VerificationStatus.draft
    status: FindingStatus = FindingStatus.draft
    reachable: Literal["confirmed", "suspected", "unreachable", "unknown"] = "unknown"
    created_at: datetime = Field(default_factory=_now)
    approved_by: str | None = None
    approved_at: datetime | None = None


class ScopeManifest(BaseModel):
    """Signed/reviewed scope. Enforced by policy gate before any action."""

    model_config = ConfigDict(extra="forbid")

    version: Literal[1] = 1
    owner: str
    created_at: datetime
    expires_at: datetime
    allow_repos: list[str] = Field(default_factory=list)
    allow_local_paths: list[str] = Field(default_factory=list)
    deny_repos: list[str] = Field(default_factory=list)
    deny_paths: list[str] = Field(default_factory=list)
    deny_domains: list[str] = Field(default_factory=list)
    mode: Literal["read_only", "active_sandbox"] = "read_only"
    allow_active_tests: bool = False
    allow_issue_filing: bool = False
    allow_pr_creation: bool = False
    max_requests_per_second: int = 0
    contacts: dict[str, str] = Field(default_factory=dict)


class RunResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    id: str = Field(default_factory=lambda: _id("run"))
    target: str
    config_profile: str
    started_at: datetime = Field(default_factory=_now)
    finished_at: datetime | None = None
    findings: list[Finding] = Field(default_factory=list)
    stats: dict[str, int] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
