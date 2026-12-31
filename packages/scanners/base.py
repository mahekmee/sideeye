from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from packages.core.schemas import Finding


@dataclass
class ScanContext:
    repo_path: Path
    repo_name: str
    run_id: str
    max_findings: int = 200


class Scanner(Protocol):
    name: str

    def scan(self, ctx: ScanContext) -> list[Finding]: ...
