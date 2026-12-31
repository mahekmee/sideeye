from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity


def test_finding_round_trip() -> None:
    f = Finding(
        run_id="run_test",
        title="Eval used",
        description="eval() detected",
        severity=Severity.high,
        confidence=Confidence.medium,
        category="code-injection",
        cwe="CWE-95",
        location=Location(repo="demo", path="app.py", line=10),
        evidence=[Evidence(kind="code_snippet", summary="matched", data={"line": "eval(x)"})],
        source="builtin-sast",
    )
    dumped = f.model_dump_json()
    loaded = Finding.model_validate_json(dumped)
    assert loaded.schema_version == 1
    assert loaded.location.path == "app.py"
    assert loaded.evidence[0].redacted is True
