from __future__ import annotations

from pathlib import Path

import pytest

from s3_explorer_tui.config import AppConfig, ConfigError, load_config, save_config, set_active_profile, upsert_profile
from s3_explorer_tui.models import Profile


def test_load_missing_config_returns_empty(tmp_path: Path) -> None:
    cfg = load_config(tmp_path / "missing.toml")
    assert cfg.active_profile is None
    assert cfg.profiles == {}


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    config = AppConfig()
    upsert_profile(
        config,
        Profile(
            name="local",
            url="http://localhost:9000",
            region="us-east-1",
            access_key="minio",
            secret_key="minio123",
            verify_tls=False,
        ),
        set_active=True,
    )

    save_config(config, path)
    loaded = load_config(path)

    assert loaded.active_profile == "local"
    assert loaded.profiles["local"].url == "http://localhost:9000"
    assert loaded.profiles["local"].addressing_style == "path"


def test_invalid_profile_raises_config_error(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        """
[settings]
active_profile = "broken"

[profiles.broken]
url = "http://localhost:9000"
region = "us-east-1"
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError):
        load_config(path)


def test_set_active_profile_requires_existing_name() -> None:
    config = AppConfig()
    with pytest.raises(ConfigError):
        set_active_profile(config, "missing")
