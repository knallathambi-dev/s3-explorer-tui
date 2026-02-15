from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .models import Profile


class ConfigError(ValueError):
    """Raised when config is missing required fields or malformed."""


@dataclass(slots=True)
class AppConfig:
    active_profile: str | None = None
    profiles: dict[str, Profile] = field(default_factory=dict)


def default_config_path() -> Path:
    xdg_config_home = os.getenv("XDG_CONFIG_HOME")
    base = Path(xdg_config_home) if xdg_config_home else Path.home() / ".config"
    return base / "s3-explorer-tui" / "config.toml"


def load_config(path: Path | None = None) -> AppConfig:
    config_path = path or default_config_path()
    if not config_path.exists():
        return AppConfig()

    raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    settings = raw.get("settings", {})
    profile_map = raw.get("profiles", {})

    profiles: dict[str, Profile] = {}
    for profile_name, profile_raw in profile_map.items():
        profiles[profile_name] = _parse_profile(profile_name, profile_raw)

    active = settings.get("active_profile")
    if active and active not in profiles:
        raise ConfigError(f"Active profile '{active}' was not found in profiles.")

    return AppConfig(active_profile=active, profiles=profiles)


def save_config(config: AppConfig, path: Path | None = None) -> Path:
    config_path = path or default_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(_serialize_config(config), encoding="utf-8")
    return config_path


def set_active_profile(config: AppConfig, profile_name: str) -> None:
    if profile_name not in config.profiles:
        raise ConfigError(f"Profile '{profile_name}' does not exist.")
    config.active_profile = profile_name


def upsert_profile(config: AppConfig, profile: Profile, set_active: bool = False) -> None:
    config.profiles[profile.name] = profile
    if set_active or config.active_profile is None:
        config.active_profile = profile.name


def _parse_profile(name: str, payload: dict[str, object]) -> Profile:
    required = ["url", "region", "access_key", "secret_key"]
    missing = [field for field in required if not payload.get(field)]
    if missing:
        raise ConfigError(f"Profile '{name}' missing required fields: {', '.join(missing)}")

    verify_tls = bool(payload.get("verify_tls", False))
    addressing_style = str(payload.get("addressing_style", "path"))

    return Profile(
        name=name,
        url=str(payload["url"]),
        region=str(payload["region"]),
        access_key=str(payload["access_key"]),
        secret_key=str(payload["secret_key"]),
        verify_tls=verify_tls,
        addressing_style=addressing_style,
    )


def _toml_escape(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _serialize_config(config: AppConfig) -> str:
    lines: list[str] = ["[settings]"]
    if config.active_profile:
        lines.append(f"active_profile = {_toml_escape(config.active_profile)}")
    else:
        lines.append("active_profile = \"\"")

    for name in sorted(config.profiles):
        profile = config.profiles[name]
        lines.extend(
            [
                "",
                f"[profiles.{name}]",
                f"url = {_toml_escape(profile.url)}",
                f"region = {_toml_escape(profile.region)}",
                f"access_key = {_toml_escape(profile.access_key)}",
                f"secret_key = {_toml_escape(profile.secret_key)}",
                f"verify_tls = {'true' if profile.verify_tls else 'false'}",
                f"addressing_style = {_toml_escape(profile.addressing_style)}",
            ]
        )

    lines.append("")
    return "\n".join(lines)
