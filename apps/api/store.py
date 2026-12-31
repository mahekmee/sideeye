from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from packages.core.schemas import Finding, RunResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    target TEXT NOT NULL,
    profile TEXT NOT NULL,
    started_at TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS findings (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    verification TEXT NOT NULL,
    fingerprint TEXT,
    data TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(id)
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_findings_run ON findings(run_id);
CREATE INDEX IF NOT EXISTS idx_findings_fingerprint ON findings(fingerprint);
"""


class DB:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def conn(self) -> Iterator[sqlite3.Connection]:
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()

    def save_run(self, run: RunResult) -> None:
        with self.conn() as c:
            c.execute(
                "INSERT OR REPLACE INTO runs (id, target, profile, started_at, data) VALUES (?, ?, ?, ?, ?)",
                (
                    run.id,
                    run.target,
                    run.config_profile,
                    run.started_at.isoformat(),
                    run.model_dump_json(),
                ),
            )
            for f in run.findings:
                c.execute(
                    "INSERT OR REPLACE INTO findings (id, run_id, severity, status, verification, fingerprint, data) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        f.id,
                        run.id,
                        f.severity.value,
                        f.status.value,
                        f.verification.value,
                        f.fingerprint,
                        f.model_dump_json(),
                    ),
                )

    def get_run(self, run_id: str) -> RunResult | None:
        with self.conn() as c:
            row = c.execute("SELECT data FROM runs WHERE id = ?", (run_id,)).fetchone()
        return RunResult.model_validate_json(row["data"]) if row else None

    def list_runs(self) -> list[RunResult]:
        with self.conn() as c:
            rows = c.execute("SELECT data FROM runs ORDER BY started_at DESC").fetchall()
        return [RunResult.model_validate_json(r["data"]) for r in rows]

    def get_finding(self, finding_id: str) -> tuple[RunResult, Finding] | None:
        with self.conn() as c:
            row = c.execute("SELECT run_id, data FROM findings WHERE id = ?", (finding_id,)).fetchone()
        if not row:
            return None
        run = self.get_run(row["run_id"])
        if not run:
            return None
        f = next((x for x in run.findings if x.id == finding_id), None)
        return (run, f) if f else None

    def set_finding_status(self, finding_id: str, status: str, actor: str, *, note: str = "") -> RunResult | None:
        from packages.core.schemas import FindingStatus

        found = self.get_finding(finding_id)
        if not found:
            return None
        run, f = found
        f.status = FindingStatus(status)
        if status == "approved":
            from datetime import datetime

            f.approved_by = actor
            f.approved_at = datetime.now(UTC)
        self.save_run(run)
        self.audit(actor, f"finding:{status}", f"{finding_id} {note}")
        return run

    def audit(self, actor: str, action: str, detail: str) -> None:
        with self.conn() as c:
            c.execute(
                "INSERT INTO audit (ts, actor, action, detail) VALUES (?, ?, ?, ?)",
                (datetime.now(UTC).isoformat(), actor, action, detail),
            )

    def audit_log(self, limit: int = 100) -> list[dict[str, str]]:
        with self.conn() as c:
            rows = c.execute(
                "SELECT ts, actor, action, detail FROM audit ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
