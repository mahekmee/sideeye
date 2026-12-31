from pathlib import Path

from packages.scanners.ai_security import AISecurityScanner
from packages.scanners.base import ScanContext


def test_ai_scanner_flags_prompt_concat(tmp_path: Path) -> None:
    (tmp_path / "agent.py").write_text(
        'system_prompt = "You are helpful" + user_input\n',
        encoding="utf-8",
    )
    findings = AISecurityScanner().scan(ScanContext(repo_path=tmp_path, repo_name="demo", run_id="run1"))
    assert any(f.category == "ai-security" for f in findings)
    assert any(f.owasp == "LLM01" for f in findings)
