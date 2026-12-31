from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity

SEVERITY_MAP = {
    "error": Severity.high,
    "warning": Severity.medium,
    "note": Severity.low,
    "none": Severity.info,
}


def load_sarif_findings(path: Path, *, run_id: str, repo_name: str, source: str) -> list[Finding]:
    data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    return parse_sarif_data(data, run_id=run_id, repo_name=repo_name, source=source)


def parse_sarif_data(data: dict[str, Any], *, run_id: str, repo_name: str, source: str) -> list[Finding]:
    findings: list[Finding] = []
    for run in data.get("runs", []):
        tool_name = ((run.get("tool") or {}).get("driver") or {}).get("name") or source
        rules = {
            r.get("id"): r
            for r in ((run.get("tool") or {}).get("driver") or {}).get("rules", [])
            if isinstance(r, dict)
        }
        for result in run.get("results", []):
            if not isinstance(result, dict):
                continue
            rule_id = str(result.get("ruleId") or "unknown")
            rule = rules.get(rule_id, {})
            message = (
                ((result.get("message") or {}).get("text")) or rule.get("shortDescription", {}).get("text") or rule_id
            )
            level = str(result.get("level") or "warning").lower()
            sev = SEVERITY_MAP.get(level, Severity.medium)
            loc0 = (result.get("locations") or [{}])[0]
            phys = (loc0.get("physicalLocation") or {}) if isinstance(loc0, dict) else {}
            artifact = (phys.get("artifactLocation") or {}).get("uri") or ""
            region = phys.get("region") or {}
            line = region.get("startLine")
            props = result.get("properties") or {}
            security_sev = str(props.get("security-severity") or "").strip()
            if security_sev:
                try:
                    score = float(security_sev)
                    sev = (
                        Severity.critical
                        if score >= 9
                        else Severity.high
                        if score >= 7
                        else Severity.medium
                        if score >= 4
                        else Severity.low
                    )
                except ValueError:
                    pass
            findings.append(
                Finding(
                    run_id=run_id,
                    title=str(rule.get("name") or rule_id),
                    description=str(message)[:1000],
                    severity=sev,
                    confidence=Confidence.medium,
                    category=str(props.get("category") or "sast"),
                    cwe=_extract_cwe(rule, props),
                    location=Location(
                        repo=repo_name,
                        path=str(artifact).replace("\\", "/"),
                        line=int(line) if isinstance(line, int) else None,
                    ),
                    evidence=[
                        Evidence(
                            kind="scanner_output",
                            summary=f"{tool_name}:{rule_id}",
                            data={"rule": rule_id, "level": level},
                        )
                    ],
                    remediation=str(
                        ((rule.get("help") or {}).get("text")) or "Review and remediate the reported issue."
                    )[:1000],
                    source=source,
                )
            )
    return findings


def _extract_cwe(rule: dict[str, Any], props: dict[str, Any]) -> str | None:
    tags: list[Any] = []
    if isinstance(rule.get("properties"), dict):
        tags = rule["properties"].get("tags") or []
    for tag in list(tags) + list(props.get("tags") or []):
        if isinstance(tag, str) and "cwe" in tag.lower():
            # formats: CWE-79, external/cwe/cwe-79
            parts = tag.upper().replace("/", "-").split("CWE-")
            if len(parts) > 1:
                num = "".join(ch for ch in parts[-1] if ch.isdigit())
                if num:
                    return f"CWE-{num}"
    return None
