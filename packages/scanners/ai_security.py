from __future__ import annotations

import re
from dataclasses import dataclass

from packages.core.redact import clamp, redact
from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity
from packages.scanners.base import ScanContext
from packages.scanners.builtin_sast import EXT_LANG, SKIP_DIRS

# Heuristic rules for LLM/agent app risks (OWASP LLM Top 10 flavored).
RULES = [
    (
        "ai-prompt-concat",
        r"(?i)(system_prompt|system message|instructions?)\s*(\+|=|f\"|\.format\().{0,80}(user|input|request|prompt)",
        "Possible prompt injection surface (untrusted input concatenated into prompt)",
        "LLM01",
        "CWE-74",
        Severity.high,
    ),
    (
        "ai-tool-shell",
        r"(?i)(tool|function_call|action)\s*[:=].{0,120}(os\.system|subprocess|exec\(|eval\()",
        "Agent/tool path reaches shell/eval execution",
        "LLM07",
        "CWE-78",
        Severity.high,
    ),
    (
        "ai-llm-eval",
        r"(?i)(llm|model|completion|response).{0,80}(eval\(|exec\(|pickle\.loads)",
        "Model output flows toward dangerous execution/deserialization",
        "LLM02",
        "CWE-94",
        Severity.high,
    ),
    (
        "ai-no-guardrails",
        r"(?i)(allow_unsafe|disable_safety|safety_mode\s*=\s*['\"]none|trust_remote_code\s*=\s*True)",
        "Safety/guardrail disabled",
        "LLM06",
        "CWE-693",
        Severity.medium,
    ),
    (
        "ai-raw-tool-output",
        r"(?i)(return|send|render).{0,60}(tool_output|function_result).{0,60}(html|innerHTML|markdown)",
        "Untrusted tool/model output may be rendered unsafely",
        "LLM02",
        "CWE-79",
        Severity.medium,
    ),
    (
        "ai-secret-in-prompt",
        r"(?i)(prompt|messages?).{0,60}(api_key|secret|password|token)",
        "Possible secret included in prompt/messages",
        "LLM06",
        "CWE-200",
        Severity.medium,
    ),
    (
        "ai-open-egress",
        r"(?i)(requests\.get|fetch\(|httpx\.get)\((user|input|url_from|model)",
        "Possible SSRF/exfil path from untrusted/model-controlled URL",
        "LLM06",
        "CWE-918",
        Severity.high,
    ),
]


@dataclass
class AISecurityScanner:
    name: str = "ai-security"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        findings: list[Finding] = []
        for p in ctx.repo_path.rglob("*"):
            if not p.is_file() or any(part in SKIP_DIRS for part in p.parts):
                continue
            if p.suffix.lower() not in EXT_LANG and p.suffix.lower() not in {
                ".md",
                ".txt",
                ".yaml",
                ".yml",
                ".json",
            }:
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for i, line in enumerate(text.splitlines(), start=1):
                for rule_id, pat, title, owasp, cwe, sev in RULES:
                    if re.search(pat, line):
                        findings.append(
                            Finding(
                                run_id=ctx.run_id,
                                title=title,
                                description=f"AI/agent security heuristic matched ({rule_id}). Review data flow and trust boundaries.",
                                severity=sev,
                                confidence=Confidence.low,
                                category="ai-security",
                                cwe=cwe,
                                owasp=owasp,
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
                                    )
                                ],
                                remediation="Separate untrusted input from system instructions, constrain tool capabilities, validate/escape outputs, and block secret/egress paths.",
                                source=self.name,
                            )
                        )
                        if len(findings) >= ctx.max_findings:
                            return findings
                        break
        return findings
