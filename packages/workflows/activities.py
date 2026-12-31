"""Activity implementations for durable scan workflows.

Pure Python (no temporalio import) so they can be unit-tested without a Temporal
server. The workflow layer only orchestrates: scan -> persist control-plane record.
Activities never file issues, never run active tests, and enforce config privacy.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from packages.core.config import SideeyeConfig
from packages.core.schemas import RunResult
from packages.orchestrator.pipeline import run_scan

VALID_VERIFY = {"off", "basic", "llm"}


def scan_repo(request: dict[str, Any]) -> dict[str, Any]:
    """Run a read-only scan for a workflow request; returns a JSON-safe RunResult dict."""
    repo_path = request.get("repo_path")
    if not isinstance(repo_path, str) or not repo_path.strip():
        raise ValueError("repo_path is required")
    verify = str(request.get("verify") or "basic")
    if verify not in VALID_VERIFY:
        raise ValueError("verify must be one of: off, basic, llm")

    config_path = request.get("config_path") or None
    cfg = SideeyeConfig.load(str(config_path) if config_path else None)
    provider = request.get("provider")
    if provider:
        cfg.llm.provider = str(provider)
    cfg.verification.mode = verify  # type: ignore[assignment]
    cfg.assert_privacy()

    result = run_scan(
        repo_path,
        cfg,
        config_name=str(config_path) if config_path else "workflow",
    )
    return result.model_dump(mode="json")


def record_run(run: dict[str, Any], actor: str = "workflow") -> str:
    """Persist a scan result into the control-plane SQLite DB (idempotent upsert by run id)."""
    from apps.api.store import DB

    result = RunResult.model_validate(run)
    base = Path(os.environ.get("SIDEEYE_DATA_DIR", ".sideeye"))
    db = DB(base / "sideeye.db")
    db.save_run(result)
    db.audit(actor or "workflow", "workflow:scan", f"{result.id} target={result.target}")
    return result.id
