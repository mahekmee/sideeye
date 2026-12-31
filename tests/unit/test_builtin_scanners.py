from pathlib import Path

from packages.scanners.base import ScanContext
from packages.scanners.builtin_sast import BuiltinSastScanner
from packages.scanners.builtin_secrets import BuiltinSecretsScanner


def test_sast_finds_eval(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("def run(x):\n    return eval(x)\n", encoding="utf-8")
    ctx = ScanContext(repo_path=tmp_path, repo_name="demo", run_id="run1")
    findings = BuiltinSastScanner().scan(ctx)
    assert any(f.category == "code-injection" and f.location.line == 2 for f in findings)


def test_secrets_scanner_redacts(tmp_path: Path) -> None:
    (tmp_path / "config.py").write_text("API_KEY = 'sk_live_ABCDEFGHIJKLMN123456'\n", encoding="utf-8")
    ctx = ScanContext(repo_path=tmp_path, repo_name="demo", run_id="run1")
    findings = BuiltinSecretsScanner().scan(ctx)
    assert findings
    evidence_line = str(findings[0].evidence[0].data["line"])
    assert "ABCDEFGHIJKLMN123456" not in evidence_line
    assert "[REDACTED]" in evidence_line
