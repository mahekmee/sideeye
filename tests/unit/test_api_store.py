from pathlib import Path

from apps.api.store import DB
from packages.core.schemas import Confidence, Evidence, Finding, Location, RunResult, Severity


def _run() -> RunResult:
    run = RunResult(target="/tmp/demo", config_profile="test")
    run.findings = [
        Finding(
            run_id=run.id,
            title="Eval used",
            description="eval() detected",
            severity=Severity.high,
            confidence=Confidence.high,
            category="code-injection",
            cwe="CWE-95",
            location=Location(repo="demo", path="app.py", line=2),
            evidence=[Evidence(kind="code_snippet", summary="matched", data={"line": "eval(x)"})],
            source="builtin-sast",
        )
    ]
    return run


def test_store_round_trip(tmp_path: Path) -> None:
    db = DB(tmp_path / "t.db")
    run = _run()
    db.save_run(run)
    loaded = db.get_run(run.id)
    assert loaded is not None
    assert loaded.findings[0].title == "Eval used"

    found = db.get_finding(run.findings[0].id)
    assert found is not None
    assert found[1].cwe == "CWE-95"


def test_approve_and_audit(tmp_path: Path) -> None:
    db = DB(tmp_path / "t.db")
    run = _run()
    db.save_run(run)
    fid = run.findings[0].id
    updated = db.set_finding_status(fid, "approved", "alice")
    assert updated is not None
    assert updated.findings[0].status.value == "approved"
    assert updated.findings[0].approved_by == "alice"
    log = db.audit_log()
    assert any(e["action"] == "finding:approved" for e in log)


def test_finding_not_found(tmp_path: Path) -> None:
    db = DB(tmp_path / "t.db")
    assert db.get_finding("nope") is None
