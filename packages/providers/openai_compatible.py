from __future__ import annotations

import os
from dataclasses import dataclass

import httpx

from packages.providers.base import ModelResponse


@dataclass
class OpenAICompatibleProvider:
    """Works with OpenAI-compatible APIs (OpenAI, vLLM, LM Studio, etc.)."""

    model: str
    base_url: str = "https://api.openai.com/v1"
    api_key_env: str = "OPENAI_API_KEY"
    timeout_seconds: int = 120
    name: str = "openai_compatible"

    def complete(self, prompt: str, *, system: str = "", json_mode: bool = False) -> ModelResponse:
        api_key = os.environ.get(self.api_key_env, "")
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload: dict[str, object] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        url = self.base_url.rstrip("/") + "/chat/completions"
        with httpx.Client(timeout=self.timeout_seconds) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        text = data["choices"][0]["message"]["content"]
        return ModelResponse(text=text, model=self.model, provider=self.name)
