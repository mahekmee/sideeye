from __future__ import annotations

from packages.core.config import LLMConfig
from packages.providers.anthropic_provider import AnthropicProvider
from packages.providers.base import ModelProvider
from packages.providers.fake import FakeProvider
from packages.providers.ollama import OllamaProvider
from packages.providers.openai_compatible import OpenAICompatibleProvider

BUILTIN_PROVIDERS = ("fake", "ollama", "openai_compatible", "anthropic")


def build_provider(cfg: LLMConfig) -> ModelProvider:
    if cfg.provider == "fake":
        return FakeProvider(model=cfg.model or "fake-1")
    if cfg.provider == "ollama":
        return OllamaProvider(
            model=cfg.model,
            base_url=cfg.base_url or "http://localhost:11434",
            timeout_seconds=cfg.timeout_seconds,
        )
    if cfg.provider == "openai_compatible":
        return OpenAICompatibleProvider(
            model=cfg.model,
            base_url=cfg.base_url or "https://api.openai.com/v1",
            api_key_env=cfg.api_key_env or "OPENAI_API_KEY",
            timeout_seconds=cfg.timeout_seconds,
        )
    if cfg.provider == "anthropic":
        return AnthropicProvider(
            model=cfg.model,
            api_key_env=cfg.api_key_env or "ANTHROPIC_API_KEY",
            base_url=cfg.base_url or "https://api.anthropic.com",
            timeout_seconds=cfg.timeout_seconds,
        )

    # Third-party provider plugins (entry point group "sideeye.providers").
    from packages.scanners.registry import discover_provider

    plugin = discover_provider(cfg.provider, cfg)
    if plugin is not None:
        return plugin  # type: ignore[no-any-return]
    raise ValueError(
        f"unknown provider: {cfg.provider} (builtin: {', '.join(BUILTIN_PROVIDERS)}; "
        "or install a plugin registering an entry point in 'sideeye.providers')"
    )
