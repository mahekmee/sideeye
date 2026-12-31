from pathlib import Path

from packages.core.config import SideeyeConfig
from packages.orchestrator.eval_runner import run_eval

GOLDEN = Path("evals/golden/basic")
EXPECTED = Path("evals/expected.json")


def test_golden_eval_hits_target() -> None:
    cfg = SideeyeConfig()  # defaults: fake provider via eval_runner override
    result = run_eval(GOLDEN, EXPECTED, cfg)
    assert result.tp >= 8, f"missed: {result.missed}"
    assert result.recall >= 0.8
    assert result.fp <= 4
