"""Plugin discovery via Python entry points.

Third-party packages can register scanners/providers without patching sideeye:

    [project.entry-points."sideeye.scanners"]
    my_scanner = "mypkg.scanner:MyScanner"      # zero-arg factory returning an object with .name + .scan(ctx)

    [project.entry-points."sideeye.providers"]
    my_model = "mypkg.provider:build_provider"  # callable(LLMConfig) -> ModelProvider

Discovery is defensive: a broken plugin must never break a scan or crash the run.
"""

from __future__ import annotations

import importlib.metadata
from typing import Any, TypedDict

from packages.scanners.base import Scanner

SCANNER_GROUP = "sideeye.scanners"
PROVIDER_GROUP = "sideeye.providers"


class PluginInfo(TypedDict):
    entry_point: str
    name: str | None
    error: str | None


def _entry_points(group: str) -> list[Any]:
    try:
        eps = importlib.metadata.entry_points(group=group)
        return list(eps)
    except Exception:
        return []


def plugin_scanner_info(group: str = SCANNER_GROUP) -> list[PluginInfo]:
    """Introspect third-party scanner plugins for display (loads + validates each one)."""
    out: list[PluginInfo] = []
    for ep in _entry_points(group):
        ep_name = str(getattr(ep, "name", "?"))
        try:
            factory = ep.load()
            obj = factory()
        except Exception as e:
            out.append({"entry_point": ep_name, "name": None, "error": str(e) or type(e).__name__})
            continue
        if callable(getattr(obj, "scan", None)) and isinstance(getattr(obj, "name", None), str):
            out.append({"entry_point": ep_name, "name": obj.name, "error": None})
        else:
            out.append({"entry_point": ep_name, "name": None, "error": "missing .name/.scan"})
    return out


def plugin_provider_info(group: str = PROVIDER_GROUP) -> list[PluginInfo]:
    """Introspect third-party provider plugins. Entry-point names are the provider names."""
    out: list[PluginInfo] = []
    for ep in _entry_points(group):
        ep_name = str(getattr(ep, "name", "?"))
        try:
            factory = ep.load()
        except Exception as e:
            out.append({"entry_point": ep_name, "name": None, "error": str(e) or type(e).__name__})
            continue
        if callable(factory):
            out.append({"entry_point": ep_name, "name": ep_name, "error": None})
        else:
            out.append({"entry_point": ep_name, "name": None, "error": "entry point is not callable"})
    return out


def discover_scanners(group: str = SCANNER_GROUP, *, errors: list[str] | None = None) -> list[Scanner]:
    scanners: list[Scanner] = []
    for ep in _entry_points(group):
        try:
            factory = ep.load()
            obj = factory()
        except Exception as e:
            if errors is not None:
                errors.append(f"plugin scanner {getattr(ep, 'name', '?')}: {e}")
            continue
        if callable(getattr(obj, "scan", None)) and isinstance(getattr(obj, "name", None), str):
            scanners.append(obj)
        elif errors is not None:
            errors.append(f"plugin scanner {getattr(ep, 'name', '?')}: missing .name/.scan")
    return scanners


def discover_provider(name: str, cfg: Any, *, group: str = PROVIDER_GROUP) -> Any | None:
    for ep in _entry_points(group):
        if getattr(ep, "name", None) != name:
            continue
        factory = ep.load()
        return factory(cfg)
    return None
