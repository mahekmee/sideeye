"""Temporal workflow + activity definitions (requires the `temporal` extra)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from temporalio import activity, workflow
from temporalio.common import RetryPolicy

from packages.workflows import activities as acts


@activity.defn(name="sideeye.scan_repo")
async def scan_repo_activity(request: dict[str, Any]) -> dict[str, Any]:
    return acts.scan_repo(request)


@activity.defn(name="sideeye.record_run")
async def record_run_activity(run: dict[str, Any], actor: str = "workflow") -> str:
    return acts.record_run(run, actor)


@workflow.defn(name="SideeyeScanWorkflow")
class ScanWorkflow:
    """Durable scan: scan activity (retried) -> persist run in control-plane DB.

    Human gate: this workflow only produces draft findings. It never files issues,
    never approves findings, and never executes code from the target repo.
    """

    @workflow.run
    async def run(self, request: dict[str, Any]) -> dict[str, Any]:
        timeout_seconds = int(request.get("scan_timeout_seconds") or 900)
        attempts = max(1, int(request.get("retries") or 2))
        run = await workflow.execute_activity(
            "sideeye.scan_repo",
            request,
            start_to_close_timeout=timedelta(seconds=timeout_seconds),
            retry_policy=RetryPolicy(maximum_attempts=attempts, non_retryable_error_types=["ValueError"]),
        )
        actor = str(request.get("actor") or "workflow")
        run_id = await workflow.execute_activity(
            "sideeye.record_run",
            args=[run, actor],
            start_to_close_timeout=timedelta(seconds=60),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
        stats = run.get("stats") or {}
        return {
            "workflow": "SideeyeScanWorkflow",
            "run_id": run_id,
            "target": run.get("target"),
            "total": stats.get("total", 0),
            "status": "completed_scan_awaiting_human_review",
            "note": "Findings are drafts; file issues only after human approval.",
        }
