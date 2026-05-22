from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml


def load_yaml_file(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML object in {path}")
    return data


def load_model_profiles(config_dir: str | Path) -> dict[str, Any]:
    return load_yaml_file(Path(config_dir) / "model_profiles.yaml")


def load_generation_defaults(config_dir: str | Path) -> dict[str, Any]:
    return load_yaml_file(Path(config_dir) / "generation_defaults.yaml")


def get_model_profile(
    config_dir: str | Path,
    profile_name: str,
    model_override: str | None = None,
) -> dict[str, Any]:
    config = load_model_profiles(config_dir)
    profiles = config.get("profiles", {})
    if profile_name not in profiles:
        raise KeyError(f"Unknown model profile: {profile_name}")
    profile = deepcopy(profiles[profile_name])
    profile["name"] = profile_name
    if model_override:
        profile["model"] = model_override
    return profile


def build_generation_config(
    config_dir: str | Path,
    model_profile_name: str = "mock",
    model_override: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    timeout_seconds: int | None = None,
    max_retries: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    model_config = load_model_profiles(config_dir)
    defaults = {}
    defaults.update(model_config.get("defaults", {}))
    defaults.update(load_generation_defaults(config_dir))

    if temperature is not None:
        defaults["temperature"] = temperature
    if max_tokens is not None:
        defaults["max_tokens"] = max_tokens
    if timeout_seconds is not None:
        defaults["timeout_seconds"] = timeout_seconds
    if max_retries is not None:
        defaults["max_retries"] = max_retries

    profile = get_model_profile(config_dir, model_profile_name, model_override)
    return profile, defaults

