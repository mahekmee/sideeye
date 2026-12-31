from __future__ import annotations

import re
from dataclasses import dataclass

from packages.core.redact import clamp, redact
from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity
from packages.scanners.base import ScanContext
from packages.scanners.builtin_sast import EXT_LANG, SKIP_DIRS

SECRET_RULES = [
    ("secret-aws-key", r"AKIA[0-9A-Z]{16}", "Possible AWS access key ID", "CWE-798", "high"),
    (
        "secret-github-token",
        r"(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}",
        "Possible GitHub token",
        "CWE-798",
        "high",
    ),
    (
        "secret-private-key",
        r"-----BEGIN (?:RSA|EC|OPENSSH|PGP) PRIVATE KEY-----",
        "Private key material",
        "CWE-321",
        "critical",
    ),
    (
        "secret-jwt",
        r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
        "Possible JWT/token",
        "CWE-798",
        "medium",
    ),
    (
        "secret-generic",
        r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}['\"]",
        "Possible hardcoded credential",
        "CWE-798",
        "medium",
    ),
]


@dataclass
class BuiltinSecretsScanner:
    name: str = "builtin-secrets"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        findings: list[Finding] = []
        for p in ctx.repo_path.rglob("*"):
            if not p.is_file() or any(part in SKIP_DIRS for part in p.parts):
                continue
            # scan common source/config files; skip big binaries by extension heuristic
            if p.suffix.lower() not in EXT_LANG and p.suffix.lower() not in {
                ".env",
                ".yaml",
                ".yml",
                ".json",
                ".toml",
                ".ini",
                ".cfg",
                ".txt",
                ".md",
            }:
                continue
            try:
                if p.stat().st_size > 512_000:
                    continue
                text = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for i, line in enumerate(text.splitlines(), start=1):
                for rule_id, pat, title, cwe, sev in SECRET_RULES:
                    if re.search(pat, line):
                        findings.append(
                            Finding(
                                run_id=ctx.run_id,
                                title=title,
                                description="Potential secret or credential material detected. Evidence is redacted.",
                                severity=Severity(sev),
                                confidence=Confidence.medium,
                                category="secret-exposure",
                                cwe=cwe,
                                location=Location(
                                    repo=ctx.repo_name,
                                    path=str(p.relative_to(ctx.repo_path)).replace("\\", "/"),
                                    line=i,
                                ),
                                evidence=[
                                    Evidence(
                                        kind="code_snippet",
                                        summary=f"matched {rule_id}",
                                        data={"line": clamp(redact(line.strip()))},
                                        redacted=True,
                                    )
                                ],
                                remediation="Rotate the credential, remove it from history, and load from a secret manager or environment variable.",
                                source=self.name,
                            )
                        )
                        if len(findings) >= ctx.max_findings:
                            return findings
                        break
        return findings
