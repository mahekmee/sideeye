from __future__ import annotations

from pathlib import Path

from packages.core.schemas import RunResult


def run_dir(base: Path, run_id: str) -> Path:
    p = base / run_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_run(run: RunResult, base: Path) -> Path:
    p = run_dir(base, run.id)
    path = p / "run.json"
    path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
    return path


def load_run(base: Path, run_id: str) -> RunResult:
    path = base / run_id / "run.json"
    return RunResult.model_validate_json(path.read_text(encoding="utf-8"))


def list_runs(base: Path) -> list[RunResult]:
    if not base.exists():
        return []
    runs: list[RunResult] = []
    for p in sorted(base.iterdir()):
        rp = p / "run.json"
        if rp.exists():
            try:
                runs.append(RunResult.model_validate_json(rp.read_text(encoding="utf-8")))
            except Exception:
                continue
    return runs
