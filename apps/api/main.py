from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from apps.api.store import DB
from packages.core.config import SideeyeConfig
from packages.orchestrator.pipeline import run_scan
from packages.providers.router import BUILTIN_PROVIDERS
from packages.scanners.registry import plugin_provider_info, plugin_scanner_info

app = FastAPI(title="sideeye", version="0.1.0", description="Local-first, human-gated red team API.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db() -> DB:
    base = Path(os.environ.get("SIDEEYE_DATA_DIR", ".sideeye"))
    return DB(base / "sideeye.db")


def require_token(x_sideeye_token: str | None = Header(default=None)) -> str:
    expected = os.environ.get("SIDEEYE_API_TOKEN")
    if expected and x_sideeye_token != expected:
        raise HTTPException(status_code=401, detail="invalid token")
    return x_sideeye_token or "local"


class ScanRequest(BaseModel):
    repo_path: str
    config_path: str | None = None
    provider: str | None = None
    verify: Literal["off", "basic", "llm"] = "basic"


class StatusRequest(BaseModel):
    status: Literal["approved", "ignored", "draft", "filed", "fixed"]
    actor: str = Field(default="local")
    note: str = ""


class GitHubScanRequest(BaseModel):
    installation_id: int = Field(gt=0)
    repo: str  # owner/name
    ref: str | None = None
    provider: str | None = None
    verify: Literal["off", "basic", "llm"] = "basic"


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def root() -> dict[str, str]:
    return {"name": "sideeye", "status": "mvp", "docs": "/docs"}


@app.get("/plugins")
def list_plugins(actor: str = Depends(require_token)) -> dict[str, Any]:
    """List built-in and third-party (entry-point) providers/scanners with load status."""
    return {
        "builtin_providers": list(BUILTIN_PROVIDERS),
        "providers": plugin_provider_info(),
        "scanners": plugin_scanner_info(),
    }


@app.get("/runs")
def list_runs(db: DB = Depends(get_db), actor: str = Depends(require_token)) -> list[dict[str, Any]]:
    return [
        {
            "id": r.id,
            "target": r.target,
            "profile": r.config_profile,
            "started_at": r.started_at,
            "stats": r.stats,
        }
        for r in db.list_runs()
    ]


@app.post("/runs")
def create_run(req: ScanRequest, db: DB = Depends(get_db), actor: str = Depends(require_token)) -> dict[str, Any]:
    cfg = SideeyeConfig.load(req.config_path)
    if req.provider:
        cfg.llm.provider = req.provider
    cfg.verification.mode = req.verify
    try:
        result = run_scan(req.repo_path, cfg, config_name=req.config_path or "default")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    db.save_run(result)
    db.audit(actor, "scan", f"{result.id} target={result.target}")
    return result.model_dump()


@app.get("/runs/{run_id}")
def get_run(run_id: str, db: DB = Depends(get_db), actor: str = Depends(require_token)) -> dict[str, Any]:
    run = db.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="run not found")
    return run.model_dump()


@app.get("/findings/{finding_id}")
def get_finding(finding_id: str, db: DB = Depends(get_db), actor: str = Depends(require_token)) -> dict[str, Any]:
    found = db.get_finding(finding_id)
    if not found:
        raise HTTPException(status_code=404, detail="finding not found")
    return found[1].model_dump()


@app.post("/findings/{finding_id}/status")
def set_finding_status(
    finding_id: str,
    req: StatusRequest,
    db: DB = Depends(get_db),
    actor: str = Depends(require_token),
) -> dict[str, Any]:
    # Hard rule: only confirmed/needs_review findings may be approved for filing.
    found = db.get_finding(finding_id)
    if not found:
        raise HTTPException(status_code=404, detail="finding not found")
    _, f = found
    if req.status == "approved" and f.verification.value == "false_positive":
        raise HTTPException(status_code=400, detail="cannot approve a false positive")
    run = db.set_finding_status(finding_id, req.status, req.actor or actor, note=req.note)
    return run.model_dump() if run else {}


@app.get("/audit")
def audit_log(db: DB = Depends(get_db), actor: str = Depends(require_token)) -> list[dict[str, str]]:
    return db.audit_log()


@app.post("/runs/github")
def create_github_run(
    req: GitHubScanRequest,
    db: DB = Depends(get_db),
    actor: str = Depends(require_token),
) -> dict[str, Any]:
    """Scan a repo installed via the GitHub App: scope -> installation token -> clone -> scan -> wipe.

    - Fail closed: no scope file, repo not allowlisted, or App credentials missing -> refuse.
    - Uses short-lived installation token (never a PAT); token never in argv/logs.
    - Clone lives in an ephemeral quarantine dir and is deleted after the scan.
    """
    from packages.github.clone import clone_repo
    from packages.policy.gate import PolicyGate
    from packages.policy.github_app_auth import GitHubAppAuth, load_private_key
    from packages.policy.github_webhook import load_scope

    scope_path = os.environ.get("SIDEEYE_SCOPE_FILE")
    if not scope_path:
        raise HTTPException(status_code=403, detail="no scope manifest configured (fail closed)")
    try:
        scope = load_scope(scope_path)
    except Exception as e:
        raise HTTPException(status_code=403, detail=f"invalid scope manifest: {e}") from e
    decision = PolicyGate(scope).can_scan_repo(req.repo)
    if not decision.allowed:
        raise HTTPException(status_code=403, detail=decision.reason)

    app_id = os.environ.get("SIDEEYE_GITHUB_APP_ID")
    if not app_id:
        raise HTTPException(status_code=503, detail="SIDEEYE_GITHUB_APP_ID not configured")
    try:
        key_pem = load_private_key()
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e

    auth = GitHubAppAuth(app_id=app_id, private_key_pem=key_pem)
    try:
        token = auth.installation_token(req.installation_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"could not mint installation token: {e}") from e

    qbase = os.environ.get("SIDEEYE_QUARANTINE_DIR")
    if qbase:
        Path(qbase).mkdir(parents=True, exist_ok=True)
    quarantine = Path(tempfile.mkdtemp(prefix="sideeye-gh-", dir=qbase or None))
    try:
        try:
            clone_dir = clone_repo(req.repo, quarantine, token, ref=req.ref)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"clone failed: {e}") from e

        cfg = SideeyeConfig.load(os.environ.get("SIDEEYE_CONFIG") or None)
        if req.provider:
            cfg.llm.provider = req.provider
        cfg.verification.mode = req.verify
        cfg.assert_privacy()
        result = run_scan(clone_dir, cfg, config_name=os.environ.get("SIDEEYE_CONFIG") or "github")
        # never persist the ephemeral local path
        result.target = f"github.com/{req.repo}"
        db.save_run(result)
        db.audit(actor, "scan:github", f"{result.id} repo={req.repo} installation={req.installation_id}")
        return result.model_dump()
    finally:
        shutil.rmtree(quarantine, ignore_errors=True)


@app.post("/webhook/github-install")
async def github_install_webhook(request: Request, db: DB = Depends(get_db)) -> dict[str, Any]:
    """Verify GitHub webhook HMAC and check scope gate for the installation.

    MVP: verifies signature and audit-logs authorized installations.
    Does NOT execute scans or write to external repos automatically.
    """
    from packages.policy.github_app import handle_event
    from packages.policy.github_webhook import load_scope, verify_signature

    secret = os.environ.get("SIDEEYE_GITHUB_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(status_code=503, detail="webhook secret not configured")
    body = await request.body()
    sig = request.headers.get("x-hub-signature-256")
    if not verify_signature(body, sig, secret):
        raise HTTPException(status_code=401, detail="invalid webhook signature")
    import json as _json

    try:
        payload = _json.loads(body)
    except Exception as e:
        raise HTTPException(status_code=400, detail="invalid payload") from e
    event = request.headers.get("x-github-event", "")
    scope_path = os.environ.get("SIDEEYE_SCOPE_FILE")
    if not scope_path:
        raise HTTPException(status_code=403, detail="no scope manifest configured (fail closed)")
    scope = load_scope(scope_path)
    result = handle_event(event, payload, scope)
    db.audit(
        "github-webhook",
        "intake",
        f"event={event} accepted={result.accepted} rejected={result.rejected} errors={result.errors}",
    )
    if result.errors and not result.accepted:
        raise HTTPException(status_code=403, detail="; ".join(result.errors))
    return {"ok": True, "accepted": result.accepted, "rejected": result.rejected}
