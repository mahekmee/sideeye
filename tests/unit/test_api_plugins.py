from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import app


class _EP:
    def __init__(self, name: str, obj: object, *, boom: bool = False) -> None:
        self.name = name
        self._obj = obj
        self._boom = boom

    def load(self):
        if self._boom:
            raise RuntimeError("broken plugin")
        return self._obj


class _Scanner:
    name = "demo-plugin"

    def scan(self, ctx):
        return []


def test_plugins_endpoint_lists_builtin_and_third_party(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SIDEEYE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("SIDEEYE_API_TOKEN", raising=False)

    def fake_entry_points(group: str):
        if group == "sideeye.scanners":
            return [_EP("demo", _Scanner), _EP("bad", None, boom=True)]
        if group == "sideeye.providers":
            return [_EP("echo", lambda cfg: object()), _EP("notfn", object())]
        return []

    monkeypatch.setattr("packages.scanners.registry._entry_points", fake_entry_points)
    client = TestClient(app)
    r = client.get("/plugins")
    assert r.status_code == 200, r.text
    data = r.json()
    assert {"fake", "ollama", "openai_compatible", "anthropic"} <= set(data["builtin_providers"])
    providers = {p["entry_point"]: p for p in data["providers"]}
    assert providers["echo"] == {"entry_point": "echo", "name": "echo", "error": None}
    assert providers["notfn"]["error"] == "entry point is not callable"
    scanners = {s["entry_point"]: s for s in data["scanners"]}
    assert scanners["demo"] == {"entry_point": "demo", "name": "demo-plugin", "error": None}
    assert scanners["bad"]["name"] is None and "broken plugin" in scanners["bad"]["error"]


def test_plugins_endpoint_requires_token_when_configured(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SIDEEYE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SIDEEYE_API_TOKEN", "secret-token")
    client = TestClient(app)
    assert client.get("/plugins").status_code == 401
    assert client.get("/plugins", headers={"X-Sideeye-Token": "secret-token"}).status_code == 200
