from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity
from packages.scanners.base import ScanContext


@dataclass
class DependencyAuditScanner:
    """Lightweight MVP dependency surface scanner.

    It flags unpinned/risky dependency declarations. Deep CVE matching is handled by
    external OSV/pip-audit/npm-audit adapters when available (next phase).
    """

    name: str = "dep-audit"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        findings: list[Finding] = []
        for req in ctx.repo_path.rglob("requirements*.txt"):
            if any(part in {".venv", "venv", "node_modules"} for part in req.parts):
                continue
            try:
                lines = req.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, start=1):
                s = line.strip()
                if not s or s.startswith("#") or s.startswith("-"):
                    continue
                if "==" not in s and ">=" in s and "<" not in s:
                    findings.append(
                        self._finding(
                            ctx,
                            req,
                            i,
                            s,
                            "Loose dependency pin",
                            "Dependency is lower-bounded but not upper-bounded/pinned; builds may pull vulnerable versions.",
                        )
                    )
                if any(x in s.lower() for x in ["http://", "git+", "file:"]):
                    findings.append(
                        self._finding(
                            ctx,
                            req,
                            i,
                            s,
                            "Non-registry or insecure dependency source",
                            "Dependency is fetched from a URL/VCS/insecure source; pin by hash/digest and prefer trusted registries.",
                            Severity.medium,
                        )
                    )
                if len(findings) >= ctx.max_findings:
                    return findings

        for pkg in ctx.repo_path.rglob("package.json"):
            if any(part in {"node_modules", ".venv", "venv"} for part in pkg.parts):
                continue
            try:
                data = json.loads(pkg.read_text(encoding="utf-8", errors="ignore"))
            except Exception:
                continue
            for section in ("dependencies", "devDependencies"):
                deps = data.get(section, {})
                if not isinstance(deps, dict):
                    continue
                for name, ver in deps.items():
                    if isinstance(ver, str) and (ver.strip() in {"*", "latest"} or ver.startswith("git+")):
                        findings.append(
                            Finding(
                                run_id=ctx.run_id,
                                title="Unpinned npm dependency",
                                description=f"{name}@{ver} is not pinned; this increases supply-chain and breakage risk.",
                                severity=Severity.medium,
                                confidence=Confidence.high,
                                category="supply-chain",
                                cwe="CWE-1104",
                                location=Location(
                                    repo=ctx.repo_name,
                                    path=str(pkg.relative_to(ctx.repo_path)).replace("\\", "/"),
                                    line=None,
                                ),
                                evidence=[
                                    Evidence(
                                        kind="scanner_output",
                                        summary="package.json dependency",
                                        data={"package": name, "version": ver, "section": section},
                                    )
                                ],
                                remediation="Pin to an exact version and use a lockfile; audit with npm audit/OSV.",
                                source=self.name,
                            )
                        )
                        if len(findings) >= ctx.max_findings:
                            return findings
        return findings

    def _finding(
        self,
        ctx: ScanContext,
        req: Path,
        line_no: int,
        value: str,
        title: str,
        msg: str,
        sev: Severity = Severity.low,
    ) -> Finding:
        return Finding(
            run_id=ctx.run_id,
            title=title,
            description=msg,
            severity=sev,
            confidence=Confidence.high,
            category="supply-chain",
            cwe="CWE-1104",
            location=Location(
                repo=ctx.repo_name,
                path=str(req.relative_to(ctx.repo_path)).replace("\\", "/"),
                line=line_no,
            ),
            evidence=[Evidence(kind="scanner_output", summary="dependency declaration", data={"value": value})],
            remediation="Pin dependencies with hashes/lockfiles and scan with OSV.",
            source=self.name,
        )
