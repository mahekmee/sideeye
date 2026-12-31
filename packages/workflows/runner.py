"""Client/worker helpers for Temporal durable scans.

Temporal is an optional dependency: `pip install -e ".[temporal]"`.
Keep the server local/trusted: workflow history and activity payloads contain finding
metadata (titles, paths, redacted snippets). Never point this at an untrusted cluster
when `privacy.mode=local`.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

DEFAULT_ADDRESS = "localhost:7233"
DEFAULT_NAMESPACE = "default"
DEFAULT_TASK_QUEUE = "sideeye-scans"
WORKFLOW_NAME = "SideeyeScanWorkflow"
VALID_VERIFY = {"off", "basic", "llm"}
MISSING_DEP = "temporalio is not installed; install with: pip install -e '.[temporal]'"


class WorkflowUnavailableError(RuntimeError):
    """Temporal SDK missing or server unreachable."""


def build_scan_request(
    repo: str | Path,
    *,
    config_path: str | None = None,
    provider: str | None = None,
    verify: str = "basic",
    actor: str = "workflow",
    scan_timeout_seconds: int = 900,
    retries: int = 2,
) -> dict[str, Any]:
    """Validate CLI inputs and build a JSON-serializable workflow request."""
    if verify not in VALID_VERIFY:
        raise ValueError("verify must be one of: off, basic, llm")
    target = Path(repo).expanduser().resolve()
    if not target.exists() or not target.is_dir():
        raise ValueError(f"target path does not exist or is not a directory: {target}")
    return {
        "repo_path": str(target),
        "config_path": config_path,
        "provider": provider,
        "verify": verify,
        "actor": actor,
        "scan_timeout_seconds": int(scan_timeout_seconds),
        "retries": int(retries),
    }


def new_workflow_id(repo_path: str | Path, *, now: float | None = None) -> str:
    ts = int(now if now is not None else time.time())
    digest = hashlib.sha256(str(repo_path).encode("utf-8")).hexdigest()[:8]
    return f"sideeye-scan-{digest}-{ts}-{uuid4().hex[:6]}"


def _client_class() -> Any:
    try:
        from temporalio.client import Client
    except ImportError as e:
        raise WorkflowUnavailableError(MISSING_DEP) from e
    return Client


async def run_scan_workflow(
    request: dict[str, Any],
    *,
    address: str = DEFAULT_ADDRESS,
    namespace: str = DEFAULT_NAMESPACE,
    task_queue: str = DEFAULT_TASK_QUEUE,
    workflow_id: str | None = None,
    wait: bool = True,
    client: Any | None = None,
) -> dict[str, Any]:
    """Start `SideeyeScanWorkflow` and (by default) wait for its result."""
    if client is None:
        client_cls = _client_class()
        try:
            client = await client_cls.connect(address, namespace=namespace)
        except Exception as e:
            raise WorkflowUnavailableError(f"could not connect to Temporal at {address}: {e}") from e

    wf_id = workflow_id or new_workflow_id(str(request.get("repo_path", "repo")))
    handle = await client.start_workflow(
        WORKFLOW_NAME,
        request,
        id=wf_id,
        task_queue=task_queue,
    )
    if not wait:
        return {
            "workflow_id": handle.id,
            "first_execution_run_id": getattr(handle, "first_execution_run_id", None),
            "status": "started",
        }
    result = await handle.result()
    out = dict(result) if isinstance(result, dict) else {"result": result}
    out.setdefault("workflow_id", handle.id)
    return out


async def run_worker(
    *,
    address: str = DEFAULT_ADDRESS,
    namespace: str = DEFAULT_NAMESPACE,
    task_queue: str = DEFAULT_TASK_QUEUE,
    client: Any | None = None,
) -> None:
    """Run a Temporal worker for scan workflows until cancelled/interrupted."""
    try:
        from temporalio.worker import Worker
    except ImportError as e:
        raise WorkflowUnavailableError(MISSING_DEP) from e
    from packages.workflows.temporal_workflow import (
        ScanWorkflow,
        record_run_activity,
        scan_repo_activity,
    )

    if client is None:
        client_cls = _client_class()
        try:
            client = await client_cls.connect(address, namespace=namespace)
        except Exception as e:
            raise WorkflowUnavailableError(f"could not connect to Temporal at {address}: {e}") from e

    worker = Worker(
        client,
        task_queue=task_queue,
        workflows=[ScanWorkflow],
        activities=[scan_repo_activity, record_run_activity],
    )
    await worker.run()
