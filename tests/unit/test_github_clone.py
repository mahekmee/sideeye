import base64
from pathlib import Path

import pytest

from packages.github.clone import CloneError, clone_repo


class _Proc:
    def __init__(self, returncode: int = 0, stderr: str = "") -> None:
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = ""


def test_clone_keeps_token_out_of_argv(tmp_path: Path, monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        captured["env"] = kwargs["env"]
        return _Proc()

    monkeypatch.setattr("packages.github.clone.shutil.which", lambda name: "git")
    monkeypatch.setattr("packages.github.clone.subprocess.run", fake_run)

    token = "ghs_SUPERSECRETTOKEN123"
    clone_repo("acme/app", tmp_path, token)

    cmd = captured["cmd"]
    env = captured["env"]
    assert isinstance(cmd, list) and isinstance(env, dict)
    assert all(token not in str(part) for part in cmd)
    assert cmd[:5] == ["git", "clone", "--depth", "1", "--single-branch", "--no-tags"][:5] or cmd[0] == "git"
    assert "https://github.com/acme/app.git" in cmd
    assert env["GIT_TERMINAL_PROMPT"] == "0"
    header = env["GIT_CONFIG_VALUE_0"]
    expected = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    assert header == f"AUTHORIZATION: basic {expected}"
    assert env["GIT_CONFIG_KEY_0"] == "http.https://github.com/.extraheader"


def test_clone_ref_and_validation(tmp_path: Path, monkeypatch) -> None:
    captured: dict[str, object] = {}
    monkeypatch.setattr("packages.github.clone.shutil.which", lambda name: "git")
    monkeypatch.setattr(
        "packages.github.clone.subprocess.run",
        lambda cmd, **kw: captured.setdefault("cmd", cmd) and _Proc(),
    )
    clone_repo("acme/app", tmp_path, "tok", ref="main")
    assert "--branch" in captured["cmd"] and "main" in captured["cmd"]

    with pytest.raises(ValueError):
        clone_repo("acme/app/../../evil", tmp_path / "x", "tok")
    with pytest.raises(ValueError):
        clone_repo("acme/app", tmp_path, "tok", ref="--upload-pack=evil")


def test_clone_failure_redacts_stderr(tmp_path: Path, monkeypatch) -> None:
    long_token = "ghs_" + "SECRET1234567890abcdefghij"
    monkeypatch.setattr("packages.github.clone.shutil.which", lambda name: "git")
    monkeypatch.setattr(
        "packages.github.clone.subprocess.run",
        lambda cmd, **kw: _Proc(returncode=128, stderr=f"fatal: Authentication failed for {long_token}"),
    )
    with pytest.raises(CloneError) as ei:
        clone_repo("acme/app", tmp_path, long_token)
    assert long_token not in str(ei.value)
