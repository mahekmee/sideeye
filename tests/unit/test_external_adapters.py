import json
from pathlib import Path

from packages.scanners.base import ScanContext
from packages.scanners.external import (
    CheckovScanner,
    TrivyScanner,
    _parse_json_stdout,
)

SARIF = {
    "runs": [
        {
            "tool": {
                "driver": {
                    "name": "Trivy",
                    "rules": [{"id": "AVD-TEST-1", "properties": {"tags": ["CWE-79"]}}],
                }
            },
            "results": [
                {
                    "ruleId": "AVD-TEST-1",
                    "level": "error",
                    "message": {"text": "XSS in template"},
                    "locations": [
                        {
                            "physicalLocation": {
                                "artifactLocation": {"uri": "templates/index.html"},
                                "region": {"startLine": 12},
                            }
                        }
                    ],
                }
            ],
        }
    ]
}


class _Proc:
    def __init__(self, stdout: str, returncode: int = 0) -> None:
        self.stdout = stdout
        self.stderr = ""
        self.returncode = returncode


def _ctx(tmp_path: Path) -> ScanContext:
    return ScanContext(repo_path=tmp_path, repo_name="demo", run_id="r1")


def test_parse_json_stdout_tolerates_log_prefix() -> None:
    assert _parse_json_stdout("") is None
    assert _parse_json_stdout("not json") is None
    assert _parse_json_stdout('INFO: downloading db\n{"a": 1}\n') == {"a": 1}


def test_trivy_parses_sarif(tmp_path: Path, monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return _Proc(json.dumps(SARIF))

    monkeypatch.setattr("packages.scanners.external._which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr("packages.scanners.external.subprocess.run", fake_run)
    findings = TrivyScanner().scan(_ctx(tmp_path))

    assert len(findings) == 1
    f = findings[0]
    assert f.source == "trivy"
    assert f.location.path == "templates/index.html"
    assert f.location.line == 12
    cmd = captured["cmd"]
    assert isinstance(cmd, list)
    assert cmd[1:3] == ["fs", "--format"] and "sarif" in cmd
    assert str(tmp_path) in cmd


def test_checkov_parses_sarif_with_log_prefix(tmp_path: Path, monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return _Proc("INFO: running checkov\n" + json.dumps(SARIF))

    monkeypatch.setattr("packages.scanners.external._which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr("packages.scanners.external.subprocess.run", fake_run)
    findings = CheckovScanner().scan(_ctx(tmp_path))

    assert len(findings) == 1
    assert findings[0].source == "checkov"
    cmd = captured["cmd"]
    assert isinstance(cmd, list)
    assert "--skip-download" in cmd and "sarif" in cmd


def test_external_scanners_skip_when_binary_missing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("packages.scanners.external._which", lambda name: None)

    def boom(*args, **kwargs):
        raise AssertionError("must not execute when binary is missing")

    monkeypatch.setattr("packages.scanners.external.subprocess.run", boom)
    assert TrivyScanner().scan(_ctx(tmp_path)) == []
    assert CheckovScanner().scan(_ctx(tmp_path)) == []


def test_external_scanners_ignore_garbage_output(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("packages.scanners.external._which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr("packages.scanners.external.subprocess.run", lambda cmd, **kw: _Proc("not-json-at-all"))
    assert TrivyScanner().scan(_ctx(tmp_path)) == []
    assert CheckovScanner().scan(_ctx(tmp_path)) == []
