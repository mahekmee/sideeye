from __future__ import annotations

import json
from pathlib import Path

from packages.core.schemas import RunResult, Severity

LEVEL = {
    Severity.critical: "error",
    Severity.high: "error",
    Severity.medium: "warning",
    Severity.low: "note",
    Severity.info: "note",
}


def write_sarif(run: RunResult, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{run.id}.sarif"
    rules = {}
    results = []
    for f in run.findings:
        rule_id = f"{f.source}/{f.category}/{f.cwe or 'no-cwe'}"
        rules[rule_id] = {"id": rule_id, "name": f.title, "shortDescription": {"text": f.title}}
        results.append(
            {
                "ruleId": rule_id,
                "level": LEVEL[f.severity],
                "message": {"text": f.description},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": f.location.path},
                            "region": {"startLine": f.location.line or 1},
                        }
                    }
                ],
                "properties": {
                    "sideeyeFindingId": f.id,
                    "verification": f.verification.value,
                    "status": f.status.value,
                },
            }
        )
    sarif = {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": "sideeye", "rules": list(rules.values())}},
                "results": results,
            }
        ],
    }
    path.write_text(json.dumps(sarif, indent=2), encoding="utf-8")
    return path
