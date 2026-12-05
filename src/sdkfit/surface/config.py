"""Diff the config surfaces: dotted keys added, removed or changed."""

import json
import tomllib

from .model import ConfigChange

CONFIG_FILES = frozenset({"pyproject.toml", "package.json", "sdkfit.toml"})


class ConfigError(ValueError):
    """A config file the review could not parse, named instead of guessed."""


def diff_config(path: str, old: str, new: str) -> list[ConfigChange]:
    """Every changed dotted key between two revisions of one config file."""
    old_values = _flatten(_load(path, old))
    new_values = _flatten(_load(path, new))
    changes: list[ConfigChange] = []
    for key in sorted(set(old_values) | set(new_values)):
        before = old_values.get(key)
        after = new_values.get(key)
        if key in old_values and key in new_values and before == after:
            continue
        changes.append(ConfigChange(path, key, before, after))
    return changes


def _load(path: str, text: str) -> dict:
    if not text.strip():
        return {}
    try:
        if path.endswith(".json"):
            data = json.loads(text)
        else:
            data = tomllib.loads(text)
    except (json.JSONDecodeError, tomllib.TOMLDecodeError) as error:
        raise ConfigError(f"{path}: {error}") from None
    return data if isinstance(data, dict) else {}


def _flatten(value: object, prefix: str = "") -> dict[str, object]:
    if isinstance(value, dict):
        flat: dict[str, object] = {}
        for key, child in value.items():
            flat.update(_flatten(child, f"{prefix}.{key}" if prefix else str(key)))
        return flat
    return {prefix: value} if prefix else {}
