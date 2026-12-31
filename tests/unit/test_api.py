from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import app


def _client(monkeypatch, tmp_path: Path) -> TestClient:
    monkeypatch.setenv("SIDEEYE_DATA_DIR", str(tmp_path / "data"))
    return TestClient(app)


def test_scan_approve_flow(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("SIDEEYE_API_TOKEN", raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("def f(x):\n    return eval(x)\n", encoding="utf-8")
    c = _client(monkeypatch, tmp_path)

    res = c.post("/runs", json={"repo_path": str(repo), "provider": "fake", "verify": "basic"})
    assert res.status_code == 200, res.text
    run = res.json()
    assert len(run["findings"]) >= 1
    fid = run["findings"][0]["id"]

    # approve requires no special permission for local; status updates and audit logs
    r2 = c.post(f"/findings/{fid}/status", json={"status": "approved", "actor": "alice", "note": "ok"})
    assert r2.status_code == 200, r2.text
    assert r2.json()["findings"][0]["status"] == "approved"

    audit = c.get("/audit").json()
    assert any(e["action"] == "finding:approved" for e in audit)
    assert any(e["action"] == "scan" for e in audit)


def test_api_token_enforced(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SIDEEYE_API_TOKEN", "secret-token")
    c = _client(monkeypatch, tmp_path)
    assert c.get("/runs").status_code == 401
    assert c.get("/runs", headers={"X-Sideeye-Token": "secret-token"}).status_code == 200


def test_webhook_rejects_bad_signature(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SIDEEYE_GITHUB_WEBHOOK_SECRET", "whsec")
    c = _client(monkeypatch, tmp_path)
    r = c.post("/webhook/github-install", content=b"{}", headers={"X-Hub-Signature-256": "sha256=bad"})
    assert r.status_code == 401


def test_webhook_fails_closed_without_scope(monkeypatch, tmp_path: Path) -> None:
    import hashlib
    import hmac

    monkeypatch.setenv("SIDEEYE_GITHUB_WEBHOOK_SECRET", "whsec")
    monkeypatch.delenv("SIDEEYE_SCOPE_FILE", raising=False)
    body = b"{}"
    sig = "sha256=" + hmac.new(b"whsec", body, hashlib.sha256).hexdigest()
    c = _client(monkeypatch, tmp_path)
    r = c.post("/webhook/github-install", content=body, headers={"X-Hub-Signature-256": sig, "X-GitHub-Event": "push"})
    assert r.status_code == 403
