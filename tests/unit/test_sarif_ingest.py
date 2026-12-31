from packages.core.schemas import Severity
from packages.scanners.sarif_ingest import parse_sarif_data


def test_parse_sarif_basic() -> None:
    data = {
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "semgrep",
                        "rules": [{"id": "py.eval", "name": "Eval", "properties": {"tags": ["CWE-95"]}}],
                    }
                },
                "results": [
                    {
                        "ruleId": "py.eval",
                        "level": "error",
                        "message": {"text": "eval is dangerous"},
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {"uri": "app.py"},
                                    "region": {"startLine": 3},
                                }
                            }
                        ],
                        "properties": {},
                    }
                ],
            }
        ]
    }
    findings = parse_sarif_data(data, run_id="run1", repo_name="demo", source="semgrep")
    assert len(findings) == 1
    f = findings[0]
    assert f.severity == Severity.high
    assert f.cwe == "CWE-95"
    assert f.location.path == "app.py"
    assert f.location.line == 3
