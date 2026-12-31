import json
from pathlib import Path

import httpx

from packages.scanners.base import ScanContext
from packages.scanners.ecosystem_osv import (
    OSVAuditScanner,
    collect_dependencies,
    parse_go_mod,
    parse_package_lock,
    parse_requirements_txt,
)

VULN = {
    "id": "GHSA-aaaa-bbbb-cccc",
    "aliases": ["CVE-2024-0001"],
    "summary": "Prototype pollution in demo package",
    "details": "Long details",
    "database_specific": {"severity": "HIGH", "cwe_ids": ["CWE-1321"]},
    "affected": [
        {
            "package": {"name": "pyyaml", "ecosystem": "PyPI"},
            "ranges": [{"events": [{"introduced": "0"}, {"fixed": "6.0.1"}]}],
        }
    ],
}


def test_parse_requirements_txt() -> None:
    text = (
        "# comment\npyyaml==5.4\nrequests[security]==2.31.0 ; python_version >= '3.8'\nflask>=2.0\n-r other.txt\n-e .\n"
    )
    deps = parse_requirements_txt(text, "requirements.txt")
    assert [(d.name, d.version, d.line) for d in deps] == [
        ("pyyaml", "5.4", 2),
        ("requests", "2.31.0", 3),
    ]
    assert all(d.ecosystem == "PyPI" for d in deps)


def test_parse_package_lock_v3() -> None:
    lock = {
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "app", "version": "1.0.0"},
            "node_modules/lodash": {"version": "4.17.20"},
            "node_modules/a/node_modules/left-pad": {"version": "1.3.0"},
        },
    }
    deps = parse_package_lock(lock, "package-lock.json")
    names = sorted((d.name, d.version) for d in deps)
    assert names == [("left-pad", "1.3.0"), ("lodash", "4.17.20")]
    assert all(d.ecosystem == "npm" for d in deps)


def test_parse_package_lock_v1() -> None:
    lock = {
        "lockfileVersion": 1,
        "dependencies": {
            "express": {"version": "4.18.2", "dependencies": {"ms": {"version": "2.0.0"}}},
        },
    }
    deps = parse_package_lock(lock, "package-lock.json")
    assert sorted((d.name, d.version) for d in deps) == [("express", "4.18.2"), ("ms", "2.0.0")]


def test_collect_dependencies_mixed_repo(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("pyyaml==5.4\n", encoding="utf-8")
    (tmp_path / "package-lock.json").write_text(
        json.dumps({"lockfileVersion": 3, "packages": {"node_modules/lodash": {"version": "4.17.20"}}}),
        encoding="utf-8",
    )
    deps = collect_dependencies(tmp_path)
    assert {(d.ecosystem, d.name, d.version) for d in deps} == {
        ("PyPI", "pyyaml", "5.4"),
        ("npm", "lodash", "4.17.20"),
    }


def _mock_scanner(tmp_path: Path) -> OSVAuditScanner:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/querybatch"):
            payload = json.loads(request.content)
            seen["queries"] = payload["queries"]
            return httpx.Response(
                200,
                json={"results": [{"vulns": [{"id": VULN["id"], "modified": "2024-01-01T00:00:00Z"}]}]},
            )
        if request.url.path.endswith(f"/vulns/{VULN['id']}"):
            return httpx.Response(200, json=VULN)
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    scanner = OSVAuditScanner(client=client)
    scanner._seen = seen  # type: ignore[attr-defined]
    return scanner


def test_osv_scanner_maps_finding(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("pyyaml==5.4\n", encoding="utf-8")
    scanner = _mock_scanner(tmp_path)
    ctx = ScanContext(repo_path=tmp_path, repo_name="demo", run_id="run1")
    findings = scanner.scan(ctx)

    assert len(findings) == 1
    f = findings[0]
    assert f.category == "dependency-cve"
    assert f.source == "osv-cve"
    assert "pyyaml 5.4" in f.title
    assert f.severity.value == "high"
    assert f.cwe == "CWE-1321"
    assert "6.0.1" in f.remediation
    assert f.location.path == "requirements.txt"
    assert f.location.line == 1
    assert f.evidence[0].data["vuln_id"] == "GHSA-aaaa-bbbb-cccc"
    assert f.evidence[0].data["fixed_versions"] == ["6.0.1"]
    assert f.confidence.value == "high"
    # privacy: only package name/ecosystem/version ever sent
    queries = scanner._seen["queries"]  # type: ignore[attr-defined]
    assert queries == [{"package": {"name": "pyyaml", "ecosystem": "PyPI"}, "version": "5.4"}]


def test_parse_go_mod() -> None:
    text = (
        "module example.com/m\n\ngo 1.22\n\n"
        "require github.com/gin-gonic/gin v1.9.1\n\n"
        "require (\n    golang.org/x/crypto v0.17.0 // indirect\n)\n"
    )
    deps = parse_go_mod(text, "go.mod")
    assert [(d.name, d.version, d.ecosystem, d.line) for d in deps] == [
        ("github.com/gin-gonic/gin", "v1.9.1", "Go", 5),
        ("golang.org/x/crypto", "v0.17.0", "Go", 8),
    ]
