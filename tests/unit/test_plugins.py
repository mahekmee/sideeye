from packages.core.config import LLMConfig
from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity
from packages.providers.base import ModelResponse
from packages.providers.router import build_provider
from packages.scanners.base import ScanContext
from packages.scanners.registry import (
    discover_scanners,
    plugin_provider_info,
    plugin_scanner_info,
)


class _FakeEP:
    def __init__(self, name: str, obj: object, *, boom: bool = False) -> None:
        self.name = name
        self._obj = obj
        self._boom = boom

    def load(self):
        if self._boom:
            raise RuntimeError("broken plugin")
        return self._obj


class _DemoScanner:
    name = "demo-plugin"

    def scan(self, ctx: ScanContext) -> list[Finding]:
        return [
            Finding(
                run_id=ctx.run_id,
                title="demo",
                description="demo",
                severity=Severity.low,
                confidence=Confidence.low,
                category="demo",
                location=Location(repo=ctx.repo_name, path="x", line=1),
                evidence=[Evidence(kind="scanner_output", summary="demo")],
                source=self.name,
            )
        ]


class _DemoProvider:
    name = "demo-llm"

    def complete(self, prompt: str, *, system: str = "", json_mode: bool = False) -> ModelResponse:
        return ModelResponse(text="ok", model="demo", provider="demo-llm")


def test_discover_scanners_and_ignore_broken(monkeypatch) -> None:
    eps = [
        _FakeEP("demo", _DemoScanner),
        _FakeEP("broken", None, boom=True),
        _FakeEP("badshape", lambda: object()),  # callable returning object without .scan
    ]
    monkeypatch.setattr("packages.scanners.registry._entry_points", lambda group: eps)
    errors: list[str] = []
    scanners = discover_scanners(errors=errors)
    assert [s.name for s in scanners] == ["demo-plugin"]
    assert any("broken" in e for e in errors)


def test_router_loads_plugin_provider(monkeypatch) -> None:
    def loader(cfg) -> _DemoProvider:
        return _DemoProvider()

    eps = [_FakeEP("demo-llm", loader)]
    monkeypatch.setattr("packages.scanners.registry._entry_points", lambda group: eps)
    cfg = LLMConfig(provider="demo-llm")
    provider = build_provider(cfg)
    assert provider.name == "demo-llm"
    assert provider.complete("hi").text == "ok"


def test_router_unknown_provider_raises(monkeypatch) -> None:
    monkeypatch.setattr("packages.scanners.registry._entry_points", lambda group: [])
    try:
        build_provider(LLMConfig(provider="nope-nope"))
    except ValueError as e:
        assert "unknown provider" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_plugin_scanner_info_reports_ok_and_errors(monkeypatch) -> None:
    eps = [
        _FakeEP("demo", _DemoScanner),
        _FakeEP("broken", None, boom=True),
        _FakeEP("badshape", lambda: object()),
    ]
    monkeypatch.setattr("packages.scanners.registry._entry_points", lambda group: eps)
    infos = plugin_scanner_info()
    assert infos[0] == {"entry_point": "demo", "name": "demo-plugin", "error": None}
    assert infos[1]["name"] is None and "broken plugin" in str(infos[1]["error"])
    assert infos[2]["error"] == "missing .name/.scan"


def test_plugin_provider_info_reports_ok_and_errors(monkeypatch) -> None:
    def loader(cfg):
        return _DemoProvider()

    eps = [
        _FakeEP("demo-llm", loader),
        _FakeEP("broken", None, boom=True),
        _FakeEP("notfn", object()),
    ]
    monkeypatch.setattr("packages.scanners.registry._entry_points", lambda group: eps)
    infos = plugin_provider_info()
    assert infos[0] == {"entry_point": "demo-llm", "name": "demo-llm", "error": None}
    assert infos[1]["name"] is None and "broken plugin" in str(infos[1]["error"])
    assert infos[2]["error"] == "entry point is not callable"
