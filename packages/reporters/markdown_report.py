from __future__ import annotations

from pathlib import Path

from packages.core.schemas import RunResult


def write_markdown(run: RunResult, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{run.id}.md"
    lines = [
        f"# sideeye run {run.id}",
        "",
        f"- Target: `{run.target}`",
        f"- Findings: {len(run.findings)}",
        "",
    ]
    for f in run.findings:
        loc = f"{f.location.path}:{f.location.line}" if f.location.line else f.location.path
        lines += [
            f"## [{f.severity.value.upper()}] {f.title}",
            f"- ID: `{f.id}`",
            f"- Category: `{f.category}`  CWE: `{f.cwe or '-'}`",
            f"- Location: `{loc}`",
            f"- Verification: `{f.verification.value}`  Status: `{f.status.value}`",
            f"- Source: `{f.source}`",
            "",
            f"{f.description}",
            "",
            f"**Remediation:** {f.remediation}",
            "",
        ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
