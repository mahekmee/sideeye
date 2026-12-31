from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from packages.agents.verifier import verify_findings
from packages.core.config import SideeyeConfig
from packages.core.schemas import Finding, RunResult, VerificationStatus
from packages.orchestrator.store import save_run
from packages.providers.router import build_provider
from packages.reporters.json_report import write_json
from packages.reporters.markdown_report import write_markdown
from packages.reporters.sarif_report import write_sarif
from packages.scanners.ai_security import AISecurityScanner
from packages.scanners.base import ScanContext, Scanner
from packages.scanners.builtin_sast import BuiltinSastScanner
from packages.scanners.builtin_secrets import BuiltinSecretsScanner
from packages.scanners.dependency_audit import DependencyAuditScanner
from packages.scanners.ecosystem_osv import OSVAuditScanner, default_cache_path
from packages.scanners.external import CheckovScanner, GitleaksScanner, SemgrepScanner, TrivyScanner
from packages.scanners.registry import discover_scanners


def _fingerprint(f: Finding) -> str:
    raw = "|".join([f.source, f.category, f.cwe or "", f.location.path, str(f.location.line or 0), f.title])
    return sha256(raw.encode("utf-8")).hexdigest()[:16]


def _dedupe(findings: list[Finding]) -> list[Finding]:
    seen: set[str] = set()
    out: list[Finding] = []
    for f in findings:
        fp = _fingerprint(f)
        f.fingerprint = fp
        if fp in seen:
            continue
        seen.add(fp)
        out.append(f)
    return out


def _basic_verify(findings: list[Finding], repo_path: Path) -> None:
    """MVP verifier pass: confirm evidence location exists; otherwise needs review.

    Phase 2 replaces/extends this with a separate LLM verifier agent.
    """
    for f in findings:
        target = repo_path / f.location.path
        if not target.exists():
            f.verification = VerificationStatus.needs_review
            continue
        if f.location.line is None:
            f.verification = VerificationStatus.needs_review
            continue
        try:
            lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
            line = lines[f.location.line - 1] if 0 < f.location.line <= len(lines) else ""
        except OSError:
            f.verification = VerificationStatus.needs_review
            continue
        # confirm the reported evidence location still exists and line is in range.
        # (Scanner already matched the rule; MVP verifier confirms location/evidence presence.)
        snippet = ""
        if f.evidence:
            snippet = str(f.evidence[0].data.get("line", ""))
        redacted = "[REDACTED]" in snippet
        if snippet and (redacted or snippet[:40] in line or line.strip()):
            f.verification = VerificationStatus.confirmed
        else:
            f.verification = VerificationStatus.needs_review


def run_scan(repo_path: str | Path, config: SideeyeConfig, *, config_name: str = "default") -> RunResult:
    config.assert_privacy()
    repo = Path(repo_path).resolve()
    if not repo.exists() or not repo.is_dir():
        raise ValueError(f"target path does not exist or is not a directory: {repo}")

    run = RunResult(target=str(repo), config_profile=config_name)
    ctx = ScanContext(repo_path=repo, repo_name=repo.name, run_id=run.id, max_findings=config.run.max_findings)

    scanners: list[Scanner] = []
    # Builtin scanners always available (deterministic, no external deps).
    if config.scanners.bandit or config.scanners.semgrep:
        scanners.append(BuiltinSastScanner())
    if config.scanners.gitleaks:
        scanners.append(BuiltinSecretsScanner())
    if config.scanners.osv or config.scanners.npm_audit:
        scanners.append(DependencyAuditScanner())
    if config.scanners.osv_lookup and (config.scanners.osv or config.scanners.npm_audit):
        scanners.append(
            OSVAuditScanner(timeout_seconds=config.scanners.osv_timeout_seconds, cache_path=default_cache_path())
        )
    # External scanners (optional): used when installed and enabled.
    if config.scanners.prefer_external and config.scanners.semgrep:
        scanners.append(SemgrepScanner(timeout_seconds=config.scanners.external_timeout_seconds))
    if config.scanners.prefer_external and config.scanners.gitleaks:
        scanners.append(GitleaksScanner(timeout_seconds=config.scanners.external_timeout_seconds))
    if config.scanners.prefer_external and config.scanners.trivy:
        scanners.append(TrivyScanner(timeout_seconds=config.scanners.external_timeout_seconds))
    if config.scanners.prefer_external and config.scanners.checkov:
        scanners.append(CheckovScanner(timeout_seconds=config.scanners.external_timeout_seconds))
    if config.scanners.ai_security:
        scanners.append(AISecurityScanner())
    if config.scanners.enable_plugins:
        plugin_errors: list[str] = []
        scanners.extend(discover_scanners(errors=plugin_errors))
        run.errors.extend(plugin_errors)

    findings: list[Finding] = []
    for scanner in scanners:
        try:
            findings.extend(scanner.scan(ctx))
        except Exception as e:
            run.errors.append(f"{scanner.name}: {e}")

    findings = _dedupe(findings)[: config.run.max_findings]

    # Verification: basic location check always; optional LLM verifier (separate pass).
    _basic_verify(findings, repo)
    mode = config.verification.mode
    if mode == "llm":
        provider = build_provider(config.llm)
        # Safe default: don't "verify" with fake model; keep basic result.
        if provider.name != "fake":
            verify_findings(findings, repo, provider, enabled=True)
        else:
            run.errors.append("verification.mode=llm with fake provider: kept basic verification")
    elif mode == "off":
        for f in findings:
            f.verification = VerificationStatus.draft

    run.findings = findings
    run.finished_at = datetime.now(UTC)
    run.stats = {
        "total": len(findings),
        "confirmed": sum(1 for f in findings if f.verification == VerificationStatus.confirmed),
        "needs_review": sum(1 for f in findings if f.verification == VerificationStatus.needs_review),
        "false_positive": sum(1 for f in findings if f.verification == VerificationStatus.false_positive),
        "critical": sum(1 for f in findings if f.severity.value == "critical"),
        "high": sum(1 for f in findings if f.severity.value == "high"),
        "medium": sum(1 for f in findings if f.severity.value == "medium"),
        "low": sum(1 for f in findings if f.severity.value == "low"),
    }

    out_dir = repo / config.reporting.output_dir
    save_run(run, out_dir)
    if "json" in config.reporting.format:
        write_json(run, out_dir / run.id)
    if "sarif" in config.reporting.format:
        write_sarif(run, out_dir / run.id)
    if "md" in config.reporting.format or "markdown" in config.reporting.format or "cli" in config.reporting.format:
        write_markdown(run, out_dir / run.id)
    return run
