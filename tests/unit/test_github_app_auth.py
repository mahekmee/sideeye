import json

import httpx
import pytest

jwt = pytest.importorskip("jwt")
cryptography = pytest.importorskip("cryptography")

from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

from packages.policy.github_app_auth import (  # noqa: E402
    GitHubAppAuth,
    create_app_jwt,
    load_private_key,
)


def _keypair() -> tuple[str, str]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    pub = (
        key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )
    return pem, pub


def test_app_jwt_claims() -> None:
    pem, pub = _keypair()
    now = 1_700_000_000
    token = create_app_jwt("12345", pem, now=now)
    claims = jwt.decode(
        token, pub, algorithms=["RS256"], issuer="12345", options={"verify_exp": False, "verify_iat": False}
    )
    assert claims["iss"] == "12345"
    assert claims["iat"] == now - 60
    assert claims["exp"] - claims["iat"] <= 600  # GitHub max 10 min


def test_installation_token_is_fetched_and_cached() -> None:
    pem, _ = _keypair()
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        assert request.url.path == "/app/installations/42/access_tokens"
        assert request.headers["authorization"].startswith("Bearer ")
        body = json.dumps({"token": "ghs_shortlived", "expires_at": "2026-01-01T01:00:00Z"})
        return httpx.Response(201, content=body, headers={"content-type": "application/json"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    auth = GitHubAppAuth(app_id="12345", private_key_pem=pem, client=client)

    t0 = 1_767_225_000.0  # before 2026-01-01T01:00:00Z
    assert auth.installation_token(42, now=t0) == "ghs_shortlived"
    assert auth.installation_token(42, now=t0 + 10) == "ghs_shortlived"
    assert len(calls) == 1  # cached, no second mint


def test_installation_token_refreshes_near_expiry() -> None:
    pem, _ = _keypair()
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            201,
            json={"token": f"ghs_{len(calls)}", "expires_at": "2026-01-01T01:00:00Z"},
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    auth = GitHubAppAuth(app_id="1", private_key_pem=pem, client=client)
    t0 = 1_767_225_600.0  # 2026-01-01T00:00:00Z
    assert auth.installation_token(7, now=t0) == "ghs_1"
    # within 60s of expiry (01:00:00Z) -> must refresh
    assert auth.installation_token(7, now=1_767_229_200.0 - 30) == "ghs_2"


def test_list_installation_repos() -> None:
    pem, _ = _keypair()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(201, json={"token": "ghs_x", "expires_at": "2030-01-01T00:00:00Z"})
        assert request.url.path == "/installation/repositories"
        assert request.headers["authorization"] == "Bearer ghs_x"
        return httpx.Response(200, json={"repositories": [{"full_name": "acme/app"}, {"full_name": "acme/web"}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    auth = GitHubAppAuth(app_id="1", private_key_pem=pem, client=client)
    assert auth.list_installation_repos(5) == ["acme/app", "acme/web"]


def test_load_private_key_from_path(tmp_path, monkeypatch) -> None:
    pem, _ = _keypair()
    p = tmp_path / "app.pem"
    p.write_text(pem, encoding="utf-8")
    monkeypatch.delenv("SIDEEYE_GITHUB_PRIVATE_KEY", raising=False)
    assert "BEGIN PRIVATE KEY" in load_private_key(path=str(p))
    with pytest.raises(RuntimeError):
        monkeypatch.delenv("SIDEEYE_GITHUB_PRIVATE_KEY_PATH", raising=False)
        load_private_key()
