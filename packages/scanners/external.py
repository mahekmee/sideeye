from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass

from packages.core.schemas import Finding
from packages.scanners.base import ScanContext
from packages.scanners.sarif_ingest import parse_sarif_data


def _which(name: str) -> str | None:
    return shutil.which(name)


def _parse_json_stdout(out: str) -> dict[str, object] | None:
    """Parse JSON from tool stdout; tolerate leading log lines before the JSON object."""
    text = out.strip()
    if not text:
        return None
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    if start == -1:
        return None
    try:
        data = json.loads(text[start:])
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


@dataclass
class TrivyScanner:
    """Trivy fs scan (vuln + misconfig + secrets) -> SARIF."""

    name: str = "trivy"
    timeout_seconds: int = 300

    def scan(self, ctx: ScanContext) -> list[Finding]:
        exe = _which("trivy")
        if not exe:
            return []
        cmd = [
            exe,
            "fs",
            "--format",
            "sarif",
            "--quiet",
            "--no-progress",
            "--scanners",
            "vuln,misconfig,secret",
            str(ctx.repo_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout_seconds, check=False)
        data = _parse_json_stdout(proc.stdout)
        if not data:
            return []
        return parse_sarif_data(data, run_id=ctx.run_id, repo_name=ctx.repo_name, source=self.name)


@dataclass
class CheckovScanner:
    """Checkov IaC scan (Terraform/K8s/Dockerfile/CloudFormation) -> SARIF."""

    name: str = "checkov"
    timeout_seconds: int = 300

    def scan(self, ctx: ScanContext) -> list[Finding]:
        exe = _which("checkov")
        if not exe:
            return []
        cmd = [
            exe,
            "-d",
            str(ctx.repo_path),
            "--output",
            "sarif",
            "--quiet",
            "--compact",
            "--skip-download",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout_seconds, check=False)
        data = _parse_json_stdout(proc.stdout)
        if not data:
            return []
        return parse_sarif_data(data, run_id=ctx.run_id, repo_name=ctx.repo_name, source=self.name)


@dataclass
class SemgrepScanner:
    name: str = "semgrep"
    timeout_seconds: int = 300

    def scan(self, ctx: ScanContext) -> list[Finding]:
        exe = _which("semgrep")
        if not exe:
            return []
        cmd = [
            exe,
            "scan",
            "--config",
            "auto",
            "--sarif",
            "--quiet",
            "--no-git-ignore",
            str(ctx.repo_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout_seconds, check=False)
        # semgrep exits nonzero when findings exist; SARIF may still be on stdout
        out = proc.stdout.strip()
        if not out:
            return []
        try:
            data = json.loads(out)
        except json.JSONDecodeError:
            return []
        return parse_sarif_data(data, run_id=ctx.run_id, repo_name=ctx.repo_name, source=self.name)


@dataclass
class GitleaksScanner:
    name: str = "gitleaks"
    timeout_seconds: int = 300

    def scan(self, ctx: ScanContext) -> list[Finding]:
        exe = _which("gitleaks")
        if not exe:
            return []
        report = ctx.repo_path / ".sideeye" / "gitleaks.sarif"
        report.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            exe,
            "detect",
            "--source",
            str(ctx.repo_path),
            "--report-format",
            "sarif",
            "--report-path",
            str(report),
            "--no-banner",
            "--exit-code",
            "0",
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout_seconds, check=False)
        if not report.exists():
            return []
        try:
            data = json.loads(report.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            return []
        return parse_sarif_data(data, run_id=ctx.run_id, repo_name=ctx.repo_name, source=self.name)
