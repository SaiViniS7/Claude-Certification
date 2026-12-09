"""Settings = config/settings.yaml (defaults, tracked) deep-merged with data/user_settings.yaml (yours, untracked)."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

from core import paths


def deep_merge(base: dict, override: dict) -> dict:
    """Return a new dict: override's values win; nested dicts merge; lists are replaced whole."""
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _read_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_defaults() -> dict:
    return _read_yaml(paths.CONFIG_FILE)


def load_overrides() -> dict:
    return _read_yaml(paths.user_settings_path())


def load_settings() -> dict:
    return deep_merge(load_defaults(), load_overrides())


def save_overrides(changes: dict) -> None:
    """Merge `changes` into the user's override file (never touches the tracked defaults)."""
    merged = deep_merge(load_overrides(), changes)
    with paths.user_settings_path().open("w", encoding="utf-8") as fh:
        yaml.safe_dump(merged, fh, sort_keys=True, allow_unicode=True)


def remove_override(*keys: str) -> None:
    """Drop top-level override keys so the defaults apply again."""
    overrides = load_overrides()
    for key in keys:
        overrides.pop(key, None)
    with paths.user_settings_path().open("w", encoding="utf-8") as fh:
        yaml.safe_dump(overrides, fh, sort_keys=True, allow_unicode=True)


def get(settings: dict, dotted: str, default: Any = None) -> Any:
    node: Any = settings
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node
