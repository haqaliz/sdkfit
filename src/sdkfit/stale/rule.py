"""The stale-knowledge rule contract: validated, checked-in, per-ecosystem rules."""

from dataclasses import dataclass
from enum import StrEnum
from importlib.resources import files
from pathlib import Path
from typing import Iterable

import yaml


class Ecosystem(StrEnum):
    """The ecosystems the bundled ruleset covers."""

    PYTHON = "python"
    TS = "ts"
    VUE = "vue"
    SWIFT = "swift"


class RuleShape(StrEnum):
    """How the deprecated name appears in source; reuses the locate site shapes."""

    CALL = "call"
    ATTRIBUTE = "attribute"
    TYPE = "type"
    IMPORT = "import"
    NEW = "new"


class RuleError(ValueError):
    """A ruleset the scanner refuses by name instead of guessing."""


@dataclass(frozen=True, slots=True)
class StaleRule:
    """One deprecated idiom, its replacement, and where it is rooted."""

    id: str
    ecosystem: Ecosystem
    module: str
    symbol: str
    chain: str
    shape: RuleShape
    title: str
    replacement: str
    since: str | None = None
    severity: str = "warning"
    docs: str | None = None
    labels: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.ecosystem, Ecosystem):
            object.__setattr__(self, "ecosystem", Ecosystem(self.ecosystem))
        if not isinstance(self.shape, RuleShape):
            object.__setattr__(self, "shape", RuleShape(self.shape))
        object.__setattr__(self, "labels", tuple(self.labels))

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "ecosystem": self.ecosystem.value,
            "module": self.module,
            "symbol": self.symbol,
            "chain": self.chain,
            "shape": self.shape.value,
            "labels": list(self.labels),
            "title": self.title,
            "replacement": self.replacement,
            "since": self.since,
            "severity": self.severity,
            "docs": self.docs,
        }


_SEVERITIES = frozenset({"error", "warning", "info"})


def bundled_rules() -> tuple[StaleRule, ...]:
    """The ruleset shipped inside the package."""
    directory = files("sdkfit.stale").joinpath("rulesets")
    return load_rules([Path(str(directory))])


def load_rules(paths: Iterable[str | Path]) -> tuple[StaleRule, ...]:
    """Load one or more YAML rulesets; a directory reads its files in name order."""
    loaded: list[StaleRule] = []
    seen: dict[str, str] = {}
    for path in _files(paths):
        for rule in _load_file(path):
            if rule.id in seen:
                raise RuleError(
                    f"duplicate rule id '{rule.id}' in {path} "
                    f"(already defined in {seen[rule.id]})"
                )
            seen[rule.id] = str(path)
            loaded.append(rule)
    return tuple(loaded)


def combine_rules(*groups: Iterable[StaleRule]) -> tuple[StaleRule, ...]:
    """Append rule groups, refusing an id that already exists in an earlier group."""
    seen: dict[str, StaleRule] = {}
    for group in groups:
        for rule in group:
            if rule.id in seen:
                raise RuleError(f"duplicate rule id '{rule.id}'")
            seen[rule.id] = rule
    return tuple(seen.values())


def _files(paths: Iterable[str | Path]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files = sorted(
                child
                for child in path.iterdir()
                if child.suffix in (".yaml", ".yml") and child.is_file()
            )
            if not files:
                raise RuleError(f"ruleset directory has no YAML files: {path}")
            found.extend(files)
        elif path.is_file():
            found.append(path)
        else:
            raise RuleError(f"ruleset not found: {path}")
    return found


def _load_file(path: Path) -> tuple[StaleRule, ...]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise RuleError(f"cannot read ruleset {path}: {error}") from None
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        raise RuleError(f"ruleset {path}: expected an 'ecosystem' and a 'rules' list")
    try:
        ecosystem = Ecosystem(data.get("ecosystem"))
    except ValueError:
        raise RuleError(
            f"ruleset {path}: unknown ecosystem {data.get('ecosystem')!r}"
        ) from None
    return tuple(_rule(path, ecosystem, item) for item in data["rules"])


def _rule(path: Path, ecosystem: Ecosystem, item: object) -> StaleRule:
    if not isinstance(item, dict):
        raise RuleError(f"ruleset {path}: every rule must be a mapping")
    rule_id = item.get("id")
    if not isinstance(rule_id, str) or not rule_id.strip():
        raise RuleError(f"ruleset {path}: rule id must be a non-empty string")
    prefix = f"rule '{rule_id}'"
    for key in ("module", "symbol", "title", "replacement"):
        value = item.get(key)
        if not isinstance(value, str) or not value.strip():
            raise RuleError(
                f"ruleset {path}: {prefix}: {key} must be a non-empty string"
            )
    try:
        shape = RuleShape(item.get("shape"))
    except ValueError:
        raise RuleError(
            f"ruleset {path}: {prefix}: unknown shape {item.get('shape')!r}"
        ) from None
    chain = item.get("chain", item["symbol"])
    if not isinstance(chain, str) or not chain.strip():
        raise RuleError(f"ruleset {path}: {prefix}: chain must be a non-empty string")
    severity = item.get("severity", "warning")
    if severity not in _SEVERITIES:
        raise RuleError(f"ruleset {path}: {prefix}: unknown severity {severity!r}")
    labels = item.get("labels", [])
    if not isinstance(labels, list) or any(
        not isinstance(label, str) or not label for label in labels
    ):
        raise RuleError(f"ruleset {path}: {prefix}: labels must be non-empty strings")
    for key in ("since", "docs"):
        value = item.get(key)
        if value is not None and not isinstance(value, str):
            raise RuleError(f"ruleset {path}: {prefix}: {key} must be a string")
    return StaleRule(
        id=rule_id,
        ecosystem=ecosystem,
        module=item["module"],
        symbol=item["symbol"],
        chain=chain,
        shape=shape,
        title=item["title"],
        replacement=item["replacement"],
        since=item.get("since"),
        severity=severity,
        docs=item.get("docs"),
        labels=tuple(labels),
    )
