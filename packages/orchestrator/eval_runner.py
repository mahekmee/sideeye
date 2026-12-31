from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from packages.core.config import SideeyeConfig
from packages.orchestrator.pipeline import run_scan


@dataclass
class EvalResult:
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    missed: list[str]
    spurious: list[str]
    verified: int = 0  # findings verifier marked confirmed
    false_positives: int = 0  # findings verifier marked false_positive (bad on golden = all TP)
    needs_review: int = 0
    within_fp_budget: bool = True


def run_eval(
    golden_dir: Path,
    expected_json: Path,
    config: SideeyeConfig,
    *,
    provider: str | None = None,
    verify: str = "basic",
) -> EvalResult:
    """Run scan against a golden repo and compare to expected.json.

    Defaults are deterministic (fake provider, external scanners off) for CI.
    Pass provider='ollama'|'anthropic'|... to benchmark a real model (bench mode).
    """
    expected = json.loads(expected_json.read_text(encoding="utf-8"))
    must_find = expected.get("must_find", [])
    forbidden = expected.get("forbidden", [])
    max_fp = int(expected.get("max_fp", 0))

    cfg = config.model_copy(deep=True)
    cfg.llm.provider = provider or "fake"
    cfg.scanners.prefer_external = False
    cfg.verification.mode = verify  # type: ignore[assignment]
    # keep golden repo clean: write reports to a temp dir, not into evals/
    import tempfile

    cfg.reporting.output_dir = str(Path(tempfile.mkdtemp(prefix="sideeye-eval-")))

    run = run_scan(golden_dir, cfg, config_name="eval")

    hits = 0
    tp_list: list[str] = []
    for spec in must_find:
        match = next(
            (
                f
                for f in run.findings
                if f.location.path == spec["path"] and spec["title_contains"].lower() in f.title.lower()
            ),
            None,
        )
        if match:
            hits += 1
            tp_list.append(f"{spec['path']}:{match.title}")
        else:
            tp_list.append(f"MISSED {spec['path']}:{spec['title_contains']}")

    spurious = []
    for f in run.findings:
        if any(spec["title_contains"].lower() in f.title.lower() for spec in forbidden):
            spurious.append(f.title)

    precision = hits / max(1, hits + len(spurious)) if hits else 0.0
    recall = hits / max(1, len(must_find)) if must_find else 0.0
    return EvalResult(
        tp=hits,
        fp=len(spurious),
        fn=len(must_find) - hits,
        precision=precision,
        recall=recall,
        missed=[t for t in tp_list if t.startswith("MISSED")],
        spurious=spurious,
        verified=sum(1 for f in run.findings if f.verification.value == "confirmed"),
        false_positives=sum(1 for f in run.findings if f.verification.value == "false_positive"),
        needs_review=sum(1 for f in run.findings if f.verification.value == "needs_review"),
        within_fp_budget=len(spurious) <= max_fp,
    )
