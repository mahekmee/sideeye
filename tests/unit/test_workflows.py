import json
from pathlib import Path
from typing import Any

import pytest

from packages.core.schemas import RunResult
from packages.workflows import activities, runner
from packages.workflows.runner import (
    WORKFLOW_NAME,
    WorkflowUnavailableError,
    build_scan_request,
    new_workflow_id,
    run_scan_workflow,
)


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("def f(x):\n    return eval(x)\n", encoding="utf-8")
    return repo


def test_build_scan_request_validates(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    req = build_scan_request(repo, provider="fake", verify="basic", actor="alice")
    assert req["repo_path"] == str(repo.resolve())
    assert req["provider"] == "fake"
    assert req["actor"] == "alice"
    assert req["verify"] == "basic"
    with pytest.raises(ValueError):
        build_scan_request(repo, verify="bogus")
    with pytest.raises(ValueError):
        build_scan_request(tmp_path / "nope")


def test_new_workflow_id_shape() -> None:
    a = new_workflow_id("/tmp/repo", now=1_700_000_000)
    b = new_workflow_id("/tmp/repo", now=1_700_000_000)
    assert a.startswith("sideeye-scan-") and "-1700000000-" in a
    assert a != b


def test_scan_repo_activity_returns_json_safe_run(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    run = activities.scan_repo({"repo_path": str(repo), "provider": "fake", "verify": "basic"})
    parsed = RunResult.model_validate(run)
    assert parsed.stats["total"] >= 1
    assert run["target"] == str(repo.resolve())
    json.dumps(run)  # must be serializable for Temporal payloads


def test_scan_repo_rejects_bad_request(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        activities.scan_repo({})
    with pytest.raises(ValueError):
        activities.scan_repo({"repo_path": str(tmp_path), "verify": "bogus"})


def test_record_run_persists_to_control_plane_db(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SIDEEYE_DATA_DIR", str(tmp_path / "data"))
    repo = _repo(tmp_path)
    run = activities.scan_repo({"repo_path": str(repo), "provider": "fake"})
    run_id = activities.record_run(run, actor="tester")
    from apps.api.store import DB

    db = DB(tmp_path / "data" / "sideeye.db")
    stored = db.get_run(run_id)
    assert stored is not None and stored.id == run["id"]
    audit = db.audit_log()
    assert any(a["actor"] == "tester" and a["action"] == "workflow:scan" for a in audit)


def test_temporal_definitions_registered() -> None:
    pytest.importorskip("temporalio")
    from packages.workflows.temporal_workflow import (
        ScanWorkflow,
        record_run_activity,
        scan_repo_activity,
    )

    assert ScanWorkflow.__temporal_workflow_definition.name == WORKFLOW_NAME
    assert scan_repo_activity.__temporal_activity_definition.name == "sideeye.scan_repo"
    assert record_run_activity.__temporal_activity_definition.name == "sideeye.record_run"


async def test_decorated_activity_runs_in_activity_environment(tmp_path: Path) -> None:
    pytest.importorskip("temporalio")
    from temporalio.testing import ActivityEnvironment

    from packages.workflows.temporal_workflow import scan_repo_activity

    repo = _repo(tmp_path)
    env = ActivityEnvironment()
    run = await env.run(scan_repo_activity, {"repo_path": str(repo), "provider": "fake", "verify": "basic"})
    assert RunResult.model_validate(run).stats["total"] >= 1


class _FakeHandle:
    def __init__(self, result: dict[str, Any]) -> None:
        self.id = "wf-test-1"
        self.first_execution_run_id = "exec-1"
        self._result = result
        self.result_called = False

    async def result(self) -> dict[str, Any]:
        self.result_called = True
        return self._result


class _FakeClient:
    def __init__(self, result: dict[str, Any]) -> None:
        self.calls: list[dict[str, Any]] = []
        self.handle = _FakeHandle(result)

    async def start_workflow(self, name: str, request: Any, *, id: str, task_queue: str) -> _FakeHandle:
        self.calls.append({"name": name, "request": request, "id": id, "task_queue": task_queue})
        self.handle.id = id
        return self.handle


async def test_run_scan_workflow_waits_for_result() -> None:
    client = _FakeClient({"run_id": "run-1", "total": 2, "status": "completed_scan_awaiting_human_review"})
    req = {"repo_path": "/tmp/repo"}
    result = await run_scan_workflow(req, task_queue="q", workflow_id="wf-test-1", client=client)
    assert client.calls == [{"name": WORKFLOW_NAME, "request": req, "id": "wf-test-1", "task_queue": "q"}]
    assert client.handle.result_called
    assert result["workflow_id"] == "wf-test-1"
    assert result["total"] == 2


async def test_run_scan_workflow_no_wait() -> None:
    client = _FakeClient({"run_id": "ignored"})
    result = await run_scan_workflow({"repo_path": "/tmp/repo"}, workflow_id="wf-x", wait=False, client=client)
    assert not client.handle.result_called
    assert result == {"workflow_id": "wf-x", "first_execution_run_id": "exec-1", "status": "started"}


async def test_run_scan_workflow_without_sdk_raises_clear_error(monkeypatch) -> None:
    def boom() -> Any:
        raise WorkflowUnavailableError(runner.MISSING_DEP)

    monkeypatch.setattr(runner, "_client_class", boom)
    with pytest.raises(WorkflowUnavailableError):
        await run_scan_workflow({"repo_path": "/tmp/repo"})
