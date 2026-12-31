from __future__ import annotations

from dataclasses import dataclass

from packages.providers.base import ModelResponse


@dataclass
class FakeProvider:
    """Deterministic provider for tests/CI and --provider fake mode."""

    name: str = "fake"
    model: str = "fake-1"

    def complete(self, prompt: str, *, system: str = "", json_mode: bool = False) -> ModelResponse:
        # Deliberately boring: no hallucinated findings, just a structured acknowledgement.
        text = (
            '{"summary":"fake provider: no LLM analysis performed","risk":"unknown","actions":[]}'
            if json_mode
            else "fake provider: no LLM analysis performed"
        )
        return ModelResponse(text=text, model=self.model, provider=self.name)
