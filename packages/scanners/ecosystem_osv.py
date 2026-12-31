"""Dependency CVE matching against OSV.dev (PyPI + npm).

Privacy: queries send ONLY (ecosystem, package name, version) — never source code.
Off by default in configs (scanners.osv_lookup). Results cached locally for 24h.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from packages.core.redact import clamp, redact
from packages.core.schemas import Confidence, Evidence, Finding, Location, Severity
from packages.scanners.base import ScanContext
from packages.scanners.builtin_sast import SKIP_DIRS

OSV_API = "https://api.osv.dev/v1"
CACHE_TTL_SECONDS = 24 * 60 * 60

SEVERITY_MAP = {
    "CRITICAL": Severity.critical,
    "HIGH": Severity.high,
    "MODERATE": Severity.medium,
    "MEDIUM": Severity.medium,
    "LOW": Severity.low,
    "UNKNOWN": Severity.medium,
}


@dataclass(frozen=True)
class Dependency:
    name: str
    version: str
    ecosystem: str  # "PyPI" | "npm"
    manifest: str  # repo-relative path
    line: int | None = None


_REQ_PIN = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._\-]*)(?:\[[^\]]*\])?\s*==\s*([A-Za-z0-9._+\-!]+)")


def parse_requirements_txt(text: str, manifest: str) -> list[Dependency]:
    deps: list[Dependency] = []
    for i, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = _REQ_PIN.match(line)
        if not m:
            continue
        name, version = m.group(1), m.group(2)
        if ";" in version:
            version = version.split(";", 1)[0]
        deps.append(Dependency(name=name, version=version, ecosystem="PyPI", manifest=manifest, line=i))
    return deps


def parse_package_lock(data: dict[str, Any], manifest: str) -> list[Dependency]:
    deps: dict[tuple[str, str], Dependency] = {}

    # lockfileVersion 2/3: "packages" keyed by "node_modules/<name>" (possibly nested)
    packages = data.get("packages")
    if isinstance(packages, dict):
        for key, meta in packages.items():
            if not key or not isinstance(meta, dict):
                continue
            if "node_modules/" not in key:
                continue  # workspace/root entry
            name = key.rsplit("node_modules/", 1)[-1]
            version = meta.get("version")
            if name and isinstance(version, str) and version:
                deps[(name, version)] = Dependency(name=name, version=version, ecosystem="npm", manifest=manifest)

    # lockfileVersion 1: nested "dependencies"
    def walk(deps_obj: dict[str, Any]) -> None:
        for name, meta in deps_obj.items():
            if not isinstance(meta, dict):
                continue
            version = meta.get("version")
            if isinstance(version, str) and version:
                deps.setdefault(
                    (name, version), Dependency(name=name, version=version, ecosystem="npm", manifest=manifest)
                )
            sub = meta.get("dependencies")
            if isinstance(sub, dict):
                walk(sub)

    if isinstance(data.get("dependencies"), dict):
        walk(data["dependencies"])
    return list(deps.values())


def parse_go_mod(text: str, manifest: str) -> list[Dependency]:
    """Parse `require` directives from a go.mod file (exact module versions)."""
    deps: list[Dependency] = []
    in_block = False
    for i, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("//", 1)[0].strip()
        if not line:
            continue
        if line.startswith("require ("):
            in_block = True
            continue
        if in_block and line == ")":
            in_block = False
            continue
        body = ""
        if in_block:
            body = line
        elif line.startswith("require "):
            body = line[len("require ") :].strip()
            if body.startswith("("):
                in_block = True
                continue
        if not body:
            continue
        parts = body.split()
        if len(parts) != 2:
            continue
        name, version = parts
        if not re.match(r"^v\d+\.\d+\.\d+", version):
            continue
        deps.append(Dependency(name=name, version=version, ecosystem="Go", manifest=manifest, line=i))
    return deps


def parse_package_json_exact(text: str, manifest: str) -> list[Dependency]:
    """Only exact pinned versions (no ^ ~ * latest or urls)."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    out: list[Dependency] = []
    for section in ("dependencies", "devDependencies"):
        obj = data.get(section)
        if not isinstance(obj, dict):
            continue
        for name, ver in obj.items():
            if isinstance(ver, str) and re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.\-]+)?", ver.strip()):
                out.append(Dependency(name=name, version=ver.strip(), ecosystem="npm", manifest=manifest))
    return out


def collect_dependencies(repo: Path) -> list[Dependency]:
    deps: list[Dependency] = []
    for p in repo.rglob("requirements*.txt"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        deps.extend(parse_requirements_txt(text, _rel(p, repo)))

    for p in repo.rglob("package-lock.json"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        if isinstance(data, dict):
            deps.extend(parse_package_lock(data, _rel(p, repo)))

    for p in repo.rglob("go.mod"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        deps.extend(parse_go_mod(text, _rel(p, repo)))

    for p in repo.rglob("package.json"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        deps.extend(parse_package_json_exact(text, _rel(p, repo)))

    # de-dup by (eco, name, version)
    seen: set[tuple[str, str, str]] = set()
    uniq: list[Dependency] = []
    for d in deps:
        k = (d.ecosystem, d.name.lower(), d.version)
        if k in seen:
            continue
        seen.add(k)
        uniq.append(d)
    return uniq


def _rel(p: Path, repo: Path) -> str:
    return str(p.relative_to(repo)).replace("\\", "/")


def _line_of(repo: Path, manifest: str, needle: str) -> int | None:
    try:
        target = repo / manifest
        for i, line in enumerate(target.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
            if needle in line:
                return i
    except OSError:
        return None
    return None


def _severity_of(vuln: dict[str, Any]) -> Severity:
    db = vuln.get("database_specific") or {}
    if isinstance(db, dict):
        sev = str(db.get("severity") or "").upper()
        if sev in SEVERITY_MAP:
            return SEVERITY_MAP[sev]
    for aff in vuln.get("affected") or []:
        if not isinstance(aff, dict):
            continue
        eco = aff.get("ecosystem_specific") or {}
        if isinstance(eco, dict):
            sev = str(eco.get("severity") or "").upper()
            if sev in SEVERITY_MAP:
                return SEVERITY_MAP[sev]
    return Severity.medium


def _cwe_of(vuln: dict[str, Any]) -> str | None:
    db = vuln.get("database_specific") or {}
    if isinstance(db, dict):
        cwes = db.get("cwe_ids")
        if isinstance(cwes, list) and cwes:
            first = str(cwes[0])
            m = re.search(r"CWE-\d+", first)
            return m.group(0) if m else None
    return None


def _fixed_versions(vuln: dict[str, Any], dep: Dependency) -> list[str]:
    fixed: list[str] = []
    for aff in vuln.get("affected") or []:
        if not isinstance(aff, dict):
            continue
        pkg = aff.get("package") or {}
        if str(pkg.get("ecosystem", "")).lower() != dep.ecosystem.lower():
            continue
        if str(pkg.get("name", "")).lower() != dep.name.lower():
            continue
        for rng in aff.get("ranges") or []:
            if not isinstance(rng, dict):
                continue
            for ev in rng.get("events") or []:
                if isinstance(ev, dict) and ev.get("fixed"):
                    fixed.append(str(ev["fixed"]))
    return sorted(set(fixed))


def vuln_to_finding(
    vuln: dict[str, Any], dep: Dependency, *, run_id: str, repo: str, repo_path: Path | None = None
) -> Finding:
    vid = str(vuln.get("id") or "OSV-UNKNOWN")
    aliases = [str(a) for a in (vuln.get("aliases") or [])]
    summary = str(vuln.get("summary") or "").strip()
    details = str(vuln.get("details") or "").strip()
    title = f"{dep.name} {dep.version}: {summary or vid}"
    fixed = _fixed_versions(vuln, dep)
    line = dep.line
    if line is None and repo_path is not None:
        if dep.manifest.endswith("package-lock.json"):
            needle = f'node_modules/{dep.name}"'
        elif dep.manifest.endswith("go.mod"):
            needle = dep.name
        else:
            needle = f'"{dep.name}"'
        line = _line_of(repo_path, dep.manifest, needle)
    return Finding(
        run_id=run_id,
        title=title[:200],
        description=clamp(
            redact(summary or details or f"Known vulnerability in {dep.name} {dep.version} ({vid})."), 1500
        ),
        severity=_severity_of(vuln),
        confidence=Confidence.high,
        category="dependency-cve",
        cwe=_cwe_of(vuln),
        location=Location(repo=repo, path=dep.manifest, line=line),
        evidence=[
            Evidence(
                kind="scanner_output",
                summary=f"OSV {vid}",
                data={
                    "vuln_id": vid,
                    "aliases": aliases,
                    "package": dep.name,
                    "version": dep.version,
                    "ecosystem": dep.ecosystem,
                    "fixed_versions": fixed,
                },
            )
        ],
        remediation=(
            f"Upgrade {dep.name} to >= {fixed[0]}."
            if fixed
            else f"Upgrade or remove {dep.name}; see https://osv.dev/vulnerability/{vid}"
        ),
        references=[f"https://osv.dev/vulnerability/{vid}"]
        + [f"https://osv.dev/vulnerability/{a}" for a in aliases[:3]],
        source="osv-cve",
    )


@dataclass
class OSVAuditScanner:
    name: str = "osv-cve"
    timeout_seconds: int = 20
    cache_path: Path | None = None
    client: httpx.Client | None = field(default=None, repr=False)

    def scan(self, ctx: ScanContext) -> list[Finding]:
        deps = collect_dependencies(ctx.repo_path)
        if not deps:
            return []

        own_client = self.client is None
        client = self.client or httpx.Client(timeout=self.timeout_seconds)
        try:
            return self._scan_with_client(client, deps, ctx)
        finally:
            if own_client:
                client.close()

    def _scan_with_client(self, client: httpx.Client, deps: list[Dependency], ctx: ScanContext) -> list[Finding]:
        queries = [{"package": {"name": d.name, "ecosystem": d.ecosystem}, "version": d.version} for d in deps]
        resp = client.post(f"{OSV_API}/querybatch", json={"queries": queries})
        resp.raise_for_status()
        results = resp.json().get("results") or []

        cache = self._load_cache()
        findings: list[Finding] = []
        for dep, res in zip(deps, results, strict=False):
            if not isinstance(res, dict):
                continue
            for stub in res.get("vulns") or []:
                vid = str((stub or {}).get("id") or "")
                if not vid:
                    continue
                vuln = cache.get(vid) or self._fetch_vuln(client, vid)
                if vuln is None:
                    vuln = {"id": vid, "summary": f"Advisory {vid} (details unavailable)"}
                else:
                    cache[vid] = vuln
                findings.append(
                    vuln_to_finding(vuln, dep, run_id=ctx.run_id, repo=ctx.repo_name, repo_path=ctx.repo_path)
                )
                if len(findings) >= ctx.max_findings:
                    self._save_cache(cache)
                    return findings
        self._save_cache(cache)
        return findings

    def _fetch_vuln(self, client: httpx.Client, vid: str) -> dict[str, Any] | None:
        try:
            r = client.get(f"{OSV_API}/vulns/{vid}")
            if r.status_code != 200:
                return None
            data = r.json()
            return data if isinstance(data, dict) else None
        except httpx.HTTPError:
            return None

    def _load_cache(self) -> dict[str, Any]:
        if self.cache_path is None or not self.cache_path.exists():
            return {}
        try:
            raw = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return {}
            if time.time() - float(raw.get("ts", 0)) > CACHE_TTL_SECONDS:
                return {}
            items = raw.get("items")
            return items if isinstance(items, dict) else {}
        except Exception:
            return {}

    def _save_cache(self, items: dict[str, Any]) -> None:
        if self.cache_path is None:
            return
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps({"ts": time.time(), "items": items}), encoding="utf-8")
        except OSError:
            pass


def default_cache_path() -> Path:
    base = os.environ.get("SIDEEYE_CACHE_DIR")
    root = Path(base) if base else Path.home() / ".cache" / "sideeye"
    return root / "osv-cache.json"
