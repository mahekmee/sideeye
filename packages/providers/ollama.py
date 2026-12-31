from __future__ import annotations

from dataclasses import dataclass

import httpx

from packages.providers.base import ModelResponse


@dataclass
class OllamaProvider:
    model: str = "qwen2.5-coder:7b-instruct"
    base_url: str = "http://localhost:11434"
    timeout_seconds: int = 120
    name: str = "ollama"

    def complete(self, prompt: str, *, system: str = "", json_mode: bool = False) -> ModelResponse:
        payload: dict[str, object] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0},
        }
        if system:
            payload["system"] = system
        if json_mode:
            payload["format"] = "json"
        url = self.base_url.rstrip("/") + "/api/generate"
        # No secrets in logs. Ollama local calls typically have no auth.
        with httpx.Client(timeout=self.timeout_seconds) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return ModelResponse(
            text=str(data.get("response", "")),
            model=self.model,
            provider=self.name,
            raw={"total_duration": data.get("total_duration")},
        )
