from pathlib import Path

from typer.testing import CliRunner

from apps.cli.main import app

runner = CliRunner()

READ_ONLY_SCOPE = """
version: 1
owner: tester
created_at: "2026-01-01T00:00:00Z"
expires_at: "2099-01-01T00:00:00Z"
allow:
  repos: []
  local_paths: ["/tmp/x"]
deny:
  repos: []
  paths: []
  domains: []
rules_of_engagement:
  mode: read_only
  allow_active_tests: false
  allow_issue_filing: false
  allow_pr_creation: false
contacts: {}
"""


def test_dynamic_refused_for_read_only_scope(tmp_path: Path) -> None:
    scope = tmp_path / "scope.yaml"
    scope.write_text(READ_ONLY_SCOPE, encoding="utf-8")
    result = runner.invoke(app, ["dynamic", "--repo", str(tmp_path), "--scope", str(scope), "--cmd", "echo hi"])
    assert result.exit_code == 2
    assert "REFUSED" in result.output


def test_dynamic_refused_without_matching_scope_file(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["dynamic", "--repo", str(tmp_path), "--scope", str(tmp_path / "missing.yaml"), "--cmd", "echo hi"]
    )
    assert result.exit_code != 0
