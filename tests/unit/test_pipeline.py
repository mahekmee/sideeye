import json
from pathlib import Path

from packages.core.config import SideeyeConfig
from packages.orchestrator.pipeline import run_scan
from packages.orchestrator.store import list_runs, load_run
from packages.scanners.builtin_sast import BuiltinSastScanner


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("def f(x):\n    return eval(x)\n", encoding="utf-8")
    return repo


def test_scan_writes_reports_and_loads_back(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cfg = SideeyeConfig()
    cfg.scanners.prefer_external = False
    cfg.reporting.format = ["json", "sarif", "md"]
    run = run_scan(repo, cfg)

    assert run.findings
    assert run.errors == []
    out = repo / cfg.reporting.output_dir
    assert (out / run.id / "run.json").exists()
    assert (out / run.id / f"{run.id}.json").exists()
    assert (out / run.id / f"{run.id}.sarif").exists()
    sarif = json.loads((out / run.id / f"{run.id}.sarif").read_text(encoding="utf-8"))
    assert sarif["version"] == "2.1.0"
    assert sarif["runs"][0]["results"]

    loaded = load_run(out, run.id)
    assert loaded.id == run.id
    assert len(list_runs(out)) == 1


def test_scanner_failure_is_isolated(tmp_path: Path, monkeypatch) -> None:
    repo = _repo(tmp_path)
    cfg = SideeyeConfig()
    cfg.scanners.prefer_external = False

    def boom(self, ctx):
        raise RuntimeError("scanner exploded")

    monkeypatch.setattr(BuiltinSastScanner, "scan", boom)
    run = run_scan(repo, cfg)
    assert any("scanner exploded" in e for e in run.errors)
    # other scanners still produced findings (e.g., secrets/dep/ai scanners may or may not have hits)
    assert run.stats["total"] == len(run.findings)


def test_verify_off_marks_drafts(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cfg = SideeyeConfig()
    cfg.scanners.prefer_external = False
    cfg.verification.mode = "off"
    run = run_scan(repo, cfg)
    assert run.findings
    assert all(f.verification.value == "draft" for f in run.findings)
