import pytest

from packages.core.config import SideeyeConfig


def test_local_mode_cannot_allow_egress() -> None:
    cfg = SideeyeConfig()
    cfg.privacy.allow_code_egress = True
    with pytest.raises(ValueError, match="local mode cannot allow_code_egress"):
        cfg.assert_privacy()


def test_run_local_requires_privacy_local() -> None:
    cfg = SideeyeConfig()
    cfg.run.mode = "local"
    cfg.privacy.mode = "cloud"
    with pytest.raises(ValueError, match=r"requires privacy\.mode=local"):
        cfg.assert_privacy()


def test_default_config_is_safe() -> None:
    cfg = SideeyeConfig()
    cfg.assert_privacy()
    assert cfg.privacy.mode == "local"
    assert cfg.privacy.allow_code_egress is False
    assert cfg.run.autonomy == "approve"
    assert cfg.reporting.create_issues is False
    assert cfg.dynamic.enabled is False
    assert cfg.dynamic.network is False
    assert cfg.dynamic.allow_runc_fallback is False
