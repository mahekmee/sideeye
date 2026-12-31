from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

GITHUB_API = "https://api.github.com"
API_VERSION = "2022-11-28"
GITHUB_HEADERS = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": API_VERSION}


def load_private_key(*, path: str | None = None, pem: str | None = None) -> str:
    """Load the GitHub App private key PEM from a file path or inline env value."""
    if pem:
        return pem
    if path:
        return Path(path).read_text(encoding="utf-8")
    env_pem = os.environ.get("SIDEEYE_GITHUB_PRIVATE_KEY")
    if env_pem:
        return env_pem.replace("\\n", "\n")
    env_path = os.environ.get("SIDEEYE_GITHUB_PRIVATE_KEY_PATH")
    if env_path:
        return Path(env_path).read_text(encoding="utf-8")
    raise RuntimeError(
        "GitHub App private key not configured (set SIDEEYE_GITHUB_PRIVATE_KEY_PATH or SIDEEYE_GITHUB_PRIVATE_KEY)"
    )


def create_app_jwt(app_id: str, private_key_pem: str, *, now: int | None = None, ttl_seconds: int = 540) -> str:
    """Create a short-lived RS256 App JWT (max 10 min, iat backdated for clock skew)."""
    import jwt

    iat = int(now if now is not None else time.time()) - 60
    payload = {"iat": iat, "exp": iat + 60 + ttl_seconds, "iss": str(app_id)}
    token = jwt.encode(payload, private_key_pem, algorithm="RS256")
    return token if isinstance(token, str) else token.decode("utf-8")


@dataclass(frozen=True)
class InstallationToken:
    installation_id: int
    token: str
    expires_at: float


@dataclass
class GitHubAppAuth:
    """Mints short-lived installation access tokens from an App JWT.

    - App JWT lives <= 10 minutes and is never cached.
    - Installation tokens are cached in memory until ~60s before expiry.
    - Tokens are never logged or persisted.
    """

    app_id: str
    private_key_pem: str
    api_base: str = GITHUB_API
    client: httpx.Client | None = field(default=None, repr=False)
    _tokens: dict[int, InstallationToken] = field(default_factory=dict, repr=False)

    def installation_token(self, installation_id: int, *, now: float | None = None) -> str:
        t = now if now is not None else time.time()
        cached = self._tokens.get(installation_id)
        if cached and cached.expires_at - 60 > t:
            return cached.token

        app_jwt = create_app_jwt(self.app_id, self.private_key_pem, now=int(t))
        headers = {**GITHUB_HEADERS, "Authorization": f"Bearer {app_jwt}"}
        url = f"{self.api_base.rstrip('/')}/app/installations/{installation_id}/access_tokens"

        own_client = self.client is None
        client = self.client or httpx.Client(timeout=30)
        try:
            resp = client.post(url, headers=headers)
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()
        finally:
            if own_client:
                client.close()

        token = str(data["token"])
        expires_at = _parse_expiry(data.get("expires_at"), fallback=t + 3600)
        # Never keep the App JWT; only the scoped, expiring installation token.
        self._tokens[installation_id] = InstallationToken(
            installation_id=installation_id, token=token, expires_at=expires_at
        )
        return token

    def list_installation_repos(self, installation_id: int) -> list[str]:
        token = self.installation_token(installation_id)
        headers = {**GITHUB_HEADERS, "Authorization": f"Bearer {token}"}
        url = f"{self.api_base.rstrip('/')}/installation/repositories?per_page=100"

        own_client = self.client is None
        client = self.client or httpx.Client(timeout=30)
        try:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        finally:
            if own_client:
                client.close()

        repos: list[str] = []
        for item in data.get("repositories") or []:
            if isinstance(item, dict) and item.get("full_name"):
                repos.append(str(item["full_name"]))
        return repos

    def clear(self) -> None:
        self._tokens.clear()


def _parse_expiry(value: Any, *, fallback: float) -> float:
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError:
            pass
    return fallback
