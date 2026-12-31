from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ModelResponse:
    text: str
    model: str
    provider: str
    raw: dict[str, object] | None = None


class ModelProvider(Protocol):
    name: str

    def complete(self, prompt: str, *, system: str = "", json_mode: bool = False) -> ModelResponse:
        """Return a completion. Implementations must not log secrets."""
        ...
