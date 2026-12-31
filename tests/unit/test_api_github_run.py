from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import app

SCOPE = """
version: 1
owner: tester
created_at: "2026-01-01T00:00:00Z"
expires_at: "2099-01-01T00:00:00Z"
allow:
  repos: ["github.com/acme/app"]
  local_paths: []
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


def _setup(monkeypatch, tmp_path: Path) -> tuple[TestClient, Path]:
    monkeypatch.setenv("SIDEEYE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("SIDEEYE_API_TOKEN", raising=False)
    scope = tmp_path / "scope.yaml"
    scope.write_text(SCOPE, encoding="utf-8")
    monkeypatch.setenv("SIDEEYE_SCOPE_FILE", str(scope))
    monkeypatch.setenv("SIDEEYE_GITHUB_APP_ID", "12345")
    monkeypatch.setenv("SIDEEYE_GITHUB_PRIVATE_KEY", "dummy-key-not-parsed")
    monkeypatch.setenv("SIDEEYE_QUARANTINE_DIR", str(tmp_path / "quarantine"))
    return TestClient(app), tmp_path


def test_github_run_scans_scoped_repo_and_cleans_quarantine(monkeypatch, tmp_path: Path) -> None:
    client, base = _setup(monkeypatch, tmp_path)
    seen: dict[str, object] = {}

    monkeypatch.setattr(
        "packages.policy.github_app_auth.GitHubAppAuth.installation_token",
        lambda self, iid, **kw: "ghs_faketoken",
    )

    def fake_clone(repo: str, dest: Path, token: str, *, ref=None) -> Path:
        seen["repo"] = repo
        seen["token"] = token
        work = dest / "repo"
        work.mkdir(parents=True, exist_ok=True)
        (work / "app.py").write_text("def f(x):\n    return eval(x)\n", encoding="utf-8")
        return work

    monkeypatch.setattr("packages.github.clone.clone_repo", fake_clone)

    r = client.post(
        "/runs/github", json={"installation_id": 42, "repo": "acme/app", "provider": "fake", "verify": "basic"}
    )
    assert r.status_code == 200, r.text
    run = r.json()
    assert run["target"] == "github.com/acme/app"
    assert run["stats"]["total"] >= 1
    assert seen["token"] == "ghs_faketoken"
    # quarantine wiped after scan
    qdir = base / "quarantine"
    assert qdir.exists() and list(qdir.iterdir()) == []


def test_github_run_refuses_unscoped_repo(monkeypatch, tmp_path: Path) -> None:
    client, _ = _setup(monkeypatch, tmp_path)
    r = client.post("/runs/github", json={"installation_id": 42, "repo": "evil/app"})
    assert r.status_code == 403
    assert "not in allow_repos" in r.json()["detail"]


def test_github_run_fails_closed_without_scope(monkeypatch, tmp_path: Path) -> None:
    client, _ = _setup(monkeypatch, tmp_path)
    monkeypatch.delenv("SIDEEYE_SCOPE_FILE")
    r = client.post("/runs/github", json={"installation_id": 42, "repo": "acme/app"})
    assert r.status_code == 403
