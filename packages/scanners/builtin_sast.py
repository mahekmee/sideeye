from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from packages.core.redact import clamp, redact
from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity
from packages.scanners.base import ScanContext

RULES: list[dict[str, str]] = [
    # Python
    {
        "id": "py-eval",
        "lang": "py",
        "pat": r"\beval\s*\(",
        "sev": "high",
        "cwe": "CWE-95",
        "cat": "code-injection",
        "title": "Use of eval()",
        "msg": "eval() can execute attacker-controlled code.",
    },
    {
        "id": "py-exec",
        "lang": "py",
        "pat": r"\bexec\s*\(",
        "sev": "high",
        "cwe": "CWE-95",
        "cat": "code-injection",
        "title": "Use of exec()",
        "msg": "exec() can execute attacker-controlled code.",
    },
    {
        "id": "py-subprocess-shell",
        "lang": "py",
        "pat": r"subprocess\.(run|Popen|call|check_output)\(.*shell\s*=\s*True",
        "sev": "high",
        "cwe": "CWE-78",
        "cat": "command-injection",
        "title": "subprocess with shell=True",
        "msg": "Shell execution can lead to command injection; prefer argument lists and shell=False.",
    },
    {
        "id": "py-os-system",
        "lang": "py",
        "pat": r"\bos\.system\s*\(",
        "sev": "high",
        "cwe": "CWE-78",
        "cat": "command-injection",
        "title": "os.system() call",
        "msg": "os.system passes a shell command string; prefer subprocess with argument lists.",
    },
    {
        "id": "py-yaml-load",
        "lang": "py",
        "pat": r"\byaml\.load\s*\([^)]*\)",
        "sev": "high",
        "cwe": "CWE-502",
        "cat": "deserialization",
        "title": "yaml.load without SafeLoader",
        "msg": "yaml.load can deserialize arbitrary objects; use yaml.safe_load or SafeLoader.",
    },
    {
        "id": "py-pickle",
        "lang": "py",
        "pat": r"\bpickle\.loads?\s*\(",
        "sev": "high",
        "cwe": "CWE-502",
        "cat": "deserialization",
        "title": "Pickle deserialization",
        "msg": "Untrusted pickle data can lead to code execution.",
    },
    {
        "id": "py-requests-verify-false",
        "lang": "py",
        "pat": r"verify\s*=\s*False",
        "sev": "medium",
        "cwe": "CWE-295",
        "cat": "tls",
        "title": "TLS verification disabled",
        "msg": "verify=False disables certificate validation.",
    },
    {
        "id": "py-hardcoded-secret",
        "lang": "py",
        "pat": r"(?i)(password|api_key|secret|token)\s*=\s*['\"][^'\"]{6,}['\"]",
        "sev": "medium",
        "cwe": "CWE-798",
        "cat": "hardcoded-secret",
        "title": "Possible hardcoded secret",
        "msg": "Hardcoded credential material should be moved to a secret manager/env var.",
    },
    # JS/TS
    {
        "id": "js-eval",
        "lang": "js",
        "pat": r"\beval\s*\(",
        "sev": "high",
        "cwe": "CWE-95",
        "cat": "code-injection",
        "title": "Use of eval()",
        "msg": "eval() can execute attacker-controlled code.",
    },
    {
        "id": "js-child-exec",
        "lang": "js",
        "pat": r"\b(child_process\.)?(exec|execSync)\s*\(",
        "sev": "high",
        "cwe": "CWE-78",
        "cat": "command-injection",
        "title": "Shell command execution",
        "msg": "exec/execSync runs a shell command string; prefer execFile/spawn with args.",
    },
    {
        "id": "js-dangerous-html",
        "lang": "js",
        "pat": r"dangerouslySetInnerHTML",
        "sev": "medium",
        "cwe": "CWE-79",
        "cat": "xss",
        "title": "dangerouslySetInnerHTML used",
        "msg": "Ensure HTML is trusted/sanitized to avoid XSS.",
    },
    {
        "id": "js-innerhtml",
        "lang": "js",
        "pat": r"\.innerHTML\s*=",
        "sev": "medium",
        "cwe": "CWE-79",
        "cat": "xss",
        "title": "innerHTML assignment",
        "msg": "Direct innerHTML assignment can lead to XSS; prefer textContent or sanitization.",
    },
    {
        "id": "js-hardcoded-secret",
        "lang": "js",
        "pat": r"(?i)(password|apiKey|secret|token)\s*[:=]\s*['\"][^'\"]{6,}['\"]",
        "sev": "medium",
        "cwe": "CWE-798",
        "cat": "hardcoded-secret",
        "title": "Possible hardcoded secret",
        "msg": "Hardcoded credential material should be moved to a secret manager/env var.",
    },
    # Go
    {
        "id": "go-shell-exec",
        "lang": "go",
        "pat": r'exec\.Command(Context)?\s*\(\s*"(sh|bash|/bin/sh|/bin/bash)"\s*,\s*"-c"',
        "sev": "high",
        "cwe": "CWE-78",
        "cat": "command-injection",
        "title": "Shell command execution in Go",
        "msg": "exec.Command with sh -c lets shell metacharacters execute; pass arguments directly instead.",
    },
    {
        "id": "go-sql-format",
        "lang": "go",
        "pat": r'(Query|Exec|QueryRow)\s*\(\s*fmt\.Sprintf\s*\(|(Query|Exec|QueryRow)\s*\(\s*"[^"]*"\s*\+',
        "sev": "high",
        "cwe": "CWE-89",
        "cat": "sql-injection",
        "title": "SQL built with string formatting/concatenation in Go",
        "msg": "Use parameterized queries (? / $1 placeholders) instead of assembling SQL strings.",
    },
    {
        "id": "go-tls-insecure",
        "lang": "go",
        "pat": r"InsecureSkipVerify\s*:\s*true",
        "sev": "medium",
        "cwe": "CWE-295",
        "cat": "tls",
        "title": "TLS verification disabled in Go",
        "msg": "InsecureSkipVerify: true disables certificate validation.",
    },
    {
        "id": "go-weak-crypto",
        "lang": "go",
        "pat": r'\b(md5|sha1)\.New\s*\(|crypto/(md5|sha1)"',
        "sev": "medium",
        "cwe": "CWE-327",
        "cat": "weak-crypto",
        "title": "Weak hash/crypto import in Go",
        "msg": "MD5/SHA-1 are weak for security-sensitive uses; prefer SHA-256 or better.",
    },
    {
        "id": "go-template-html",
        "lang": "go",
        "pat": r"template\.HTML\s*\(",
        "sev": "medium",
        "cwe": "CWE-79",
        "cat": "xss",
        "title": "Unsafe template.HTML in Go",
        "msg": "template.HTML bypasses HTML escaping; ensure input is trusted or sanitized.",
    },
    {
        "id": "go-hardcoded-secret",
        "lang": "go",
        "pat": r'(?i)(password|passwd|api_?key|secret|auth_?token|access_?token)\s*:?=\s*"[^"]{8,}"',
        "sev": "medium",
        "cwe": "CWE-798",
        "cat": "hardcoded-secret",
        "title": "Possible hardcoded secret in Go",
        "msg": "Hardcoded credential material should come from env/secret manager.",
    },
    # Java
    {
        "id": "java-runtime-exec",
        "lang": "java",
        "pat": r"Runtime\.getRuntime\(\)\.exec\s*\(|ProcessBuilder\s*\(",
        "sev": "high",
        "cwe": "CWE-78",
        "cat": "command-injection",
        "title": "Process execution in Java",
        "msg": "Runtime.exec/ProcessBuilder with untrusted input can lead to command injection; avoid shell and validate input.",
    },
    {
        "id": "java-sql-concat",
        "lang": "java",
        "pat": r'execute(Query|Update|Batch)?\s*\(\s*"[^"]*"\s*\+',
        "sev": "high",
        "cwe": "CWE-89",
        "cat": "sql-injection",
        "title": "SQL built with string concatenation in Java",
        "msg": "Use PreparedStatement with parameters instead of concatenating SQL.",
    },
    {
        "id": "java-deserialization",
        "lang": "java",
        "pat": r"\b(ObjectInputStream|XMLDecoder|readObject\s*\()",
        "sev": "high",
        "cwe": "CWE-502",
        "cat": "deserialization",
        "title": "Native Java deserialization",
        "msg": "Untrusted Java serialization can lead to remote code execution; use a strict allowlist or safe format.",
    },
    {
        "id": "java-weak-crypto",
        "lang": "java",
        "pat": r'Cipher\.getInstance\s*\(\s*"(DES|DESede|RC2|RC4|Blowfish|AES/ECB)',
        "sev": "medium",
        "cwe": "CWE-327",
        "cat": "weak-crypto",
        "title": "Weak cipher in Java",
        "msg": "Use AES-GCM (or ChaCha20-Poly1305) instead of weak modes/ciphers.",
    },
    {
        "id": "java-weak-hash",
        "lang": "java",
        "pat": r'MessageDigest\.getInstance\s*\(\s*"(MD5|SHA-?1)"',
        "sev": "medium",
        "cwe": "CWE-327",
        "cat": "weak-crypto",
        "title": "Weak hash algorithm in Java",
        "msg": "MD5/SHA-1 are weak for security-sensitive uses; prefer SHA-256 or better.",
    },
    {
        "id": "java-jndi-lookup",
        "lang": "java",
        "pat": r"\.lookup\s*\(\s*[^)]*(\+|\bgetParameter\b|\brequest\b)",
        "sev": "high",
        "cwe": "CWE-917",
        "cat": "code-injection",
        "title": "Possible JNDI injection",
        "msg": "JNDI lookups with attacker-controlled names enable remote class loading / RCE; validate or disable remote codebase.",
    },
    {
        "id": "java-script-engine",
        "lang": "java",
        "pat": r"(ScriptEngine|ScriptEngineManager)[^;]*\.eval\s*\(|\bengine\.eval\s*\(",
        "sev": "high",
        "cwe": "CWE-95",
        "cat": "code-injection",
        "title": "Dynamic script evaluation in Java",
        "msg": "eval of untrusted script lets attackers execute arbitrary code.",
    },
    {
        "id": "java-hardcoded-secret",
        "lang": "java",
        "pat": r'(?i)(String\s+)?(password|passwd|api_?key|secret|auth_?token|access_?token)\s*=\s*"[^"]{8,}"',
        "sev": "medium",
        "cwe": "CWE-798",
        "cat": "hardcoded-secret",
        "title": "Possible hardcoded secret in Java",
        "msg": "Hardcoded credential material should come from env/secret manager.",
    },
]

EXT_LANG = {
    ".py": "py",
    ".js": "js",
    ".ts": "js",
    ".tsx": "js",
    ".jsx": "js",
    ".mjs": "js",
    ".cjs": "js",
    ".go": "go",
    ".java": "java",
}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "dist", "build", "__pycache__", ".sideeye"}


@dataclass
class BuiltinSastScanner:
    name: str = "builtin-sast"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        findings: list[Finding] = []
        for path in _iter_source_files(ctx.repo_path):
            lang = EXT_LANG.get(path.suffix.lower())
            if not lang:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for i, line in enumerate(text.splitlines(), start=1):
                for rule in RULES:
                    if rule["lang"] != lang:
                        continue
                    if re.search(rule["pat"], line):
                        findings.append(
                            Finding(
                                run_id=ctx.run_id,
                                title=rule["title"],
                                description=rule["msg"],
                                severity=Severity(rule["sev"]),
                                confidence=Confidence.medium,
                                category=rule["cat"],
                                cwe=rule["cwe"],
                                location=Location(
                                    repo=ctx.repo_name,
                                    path=str(path.relative_to(ctx.repo_path)).replace("\\", "/"),
                                    line=i,
                                ),
                                evidence=[
                                    Evidence(
                                        kind="code_snippet",
                                        summary=f"matched {rule['id']}",
                                        data={"line": clamp(redact(line.strip()))},
                                    )
                                ],
                                remediation="Review the pattern and replace with a safe alternative. Validate inputs and avoid shell/deserialization of untrusted data.",
                                source=self.name,
                            )
                        )
                        if len(findings) >= ctx.max_findings:
                            return findings
        return findings


def _iter_source_files(root: Path) -> Iterator[Path]:
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.suffix.lower() in EXT_LANG:
            yield p
