from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class LLMConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # builtin: fake | ollama | openai_compatible | anthropic, or any plugin provider name
    provider: str = "fake"
    model: str = "local-model"
    base_url: str = ""
    api_key_env: str = ""
    temperature: float = 0
    max_tokens: int = 4096
    timeout_seconds: int = 120


class PrivacyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["local", "hybrid", "cloud"] = "local"
    redact_secrets: bool = True
    allow_code_egress: bool = False


class RunConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["local", "hybrid", "cloud"] = "local"
    autonomy: Literal["suggest", "approve", "auto_own"] = "approve"
    max_findings: int = 200
    fail_on: Literal["none", "low", "medium", "high", "critical"] = "high"


class ScannersConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    semgrep: bool = True
    gitleaks: bool = True
    osv: bool = True
    bandit: bool = True
    npm_audit: bool = True
    ai_security: bool = True
    # dependency CVE matching via api.osv.dev (sends ONLY package name+ecosystem+version, never code)
    osv_lookup: bool = False
    osv_timeout_seconds: int = 20
    prefer_external: bool = True  # use semgrep/gitleaks/trivy/checkov binaries when installed
    trivy: bool = True
    checkov: bool = True
    enable_plugins: bool = True  # discover third-party scanners via entry points
    external_timeout_seconds: int = 300


class VerificationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = True
    # "separate" = use llm config but isolated prompt; future: different provider/model
    mode: Literal["off", "basic", "llm"] = "basic"


class DynamicConfig(BaseModel):
    """Sandboxed dynamic testing (gVisor). Disabled by default; scope-gated at runtime."""

    model_config = ConfigDict(extra="forbid")
    enabled: bool = False
    image: str = "python:3.12-slim"
    timeout_seconds: int = 60
    memory: str = "512m"
    pids_limit: int = 128
    cpus: str = "1.0"
    allow_runc_fallback: bool = False  # weaker isolation; explicit opt-in only
    network: bool = False  # network in sandbox requires scope ROE justification


class ReportingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    format: list[str] = Field(default_factory=lambda: ["cli", "json"])
    output_dir: str = ".sideeye/runs"
    create_issues: bool = False


class WorkflowConfig(BaseModel):
    """Temporal durable scan execution (optional extra: sideeye[temporal])."""

    model_config = ConfigDict(extra="forbid")
    address: str = "localhost:7233"
    namespace: str = "default"
    task_queue: str = "sideeye-scans"
    scan_timeout_seconds: int = 900
    retries: int = 2


class SideeyeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run: RunConfig = Field(default_factory=RunConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    privacy: PrivacyConfig = Field(default_factory=PrivacyConfig)
    scanners: ScannersConfig = Field(default_factory=ScannersConfig)
    verification: VerificationConfig = Field(default_factory=VerificationConfig)
    dynamic: DynamicConfig = Field(default_factory=DynamicConfig)
    reporting: ReportingConfig = Field(default_factory=ReportingConfig)
    workflows: WorkflowConfig = Field(default_factory=WorkflowConfig)

    @classmethod
    def load(cls, path: str | Path | None) -> SideeyeConfig:
        if path is None:
            return cls()
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            raise ValueError("config must be a YAML mapping")
        return cls.model_validate(data)

    def assert_privacy(self) -> None:
        # Hard enforcement: local mode never allows code egress.
        if self.privacy.mode == "local" and self.privacy.allow_code_egress:
            raise ValueError("invalid config: local mode cannot allow_code_egress")
        if self.run.mode == "local" and self.privacy.mode != "local":
            raise ValueError("invalid config: run.mode=local requires privacy.mode=local")
