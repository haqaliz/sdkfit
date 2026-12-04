"""The surface-diff report contracts: symbols, OpenAPI changes and config values."""

import json
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Sequence

from sdkfit.detect import Change, Unanalyzed
from sdkfit.locate import AmbiguousGroup, Site


class SymbolKind(StrEnum):
    ADDED = "symbol_added"
    REMOVED = "symbol_removed"
    SIGNATURE_CHANGED = "signature_changed"


@dataclass(frozen=True, slots=True)
class SymbolChange:
    """One public symbol that appeared, vanished or changed its written signature."""

    kind: SymbolKind
    language: str
    path: str
    symbol: str
    before: str | None
    after: str | None
    call_sites: Sequence[Site] = ()
    ambiguous: Sequence[AmbiguousGroup] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.kind, SymbolKind):
            object.__setattr__(self, "kind", SymbolKind(self.kind))
        object.__setattr__(self, "call_sites", tuple(self.call_sites))
        object.__setattr__(self, "ambiguous", tuple(self.ambiguous))

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind.value,
            "language": self.language,
            "path": self.path,
            "symbol": self.symbol,
            "before": self.before,
            "after": self.after,
            "call_sites": [site.to_dict() for site in self.call_sites],
            "ambiguous": [group.to_dict() for group in self.ambiguous],
        }


@dataclass(frozen=True, slots=True)
class SpecDiff:
    """One OpenAPI document's shipped T1 changes."""

    path: str
    changes: Sequence[Change]
    unanalyzed: Sequence[Unanalyzed] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "changes", tuple(self.changes))
        object.__setattr__(self, "unanalyzed", tuple(self.unanalyzed))

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "changes": [change.to_dict() for change in self.changes],
            "unanalyzed": [item.to_dict() for item in self.unanalyzed],
        }


@dataclass(frozen=True, slots=True)
class ConfigChange:
    """One dotted config key added, removed or changed between the two revisions."""

    path: str
    key: str
    before: object = None
    after: object = None

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "key": self.key,
            "before": self.before,
            "after": self.after,
        }


@dataclass(frozen=True, slots=True)
class ReviewReport:
    """Everything the branch changed at the surface level, canonically ordered."""

    base: str
    head: str
    files: int
    symbols: Sequence[SymbolChange] = ()
    specs: Sequence[SpecDiff] = ()
    config: Sequence[ConfigChange] = ()
    unanalyzed: Sequence[str] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        object.__setattr__(self, "symbols", tuple(self.symbols))
        object.__setattr__(self, "specs", tuple(self.specs))
        object.__setattr__(self, "config", tuple(self.config))
        object.__setattr__(self, "unanalyzed", tuple(self.unanalyzed))

    @property
    def changed(self) -> bool:
        return bool(self.symbols or self.specs or self.config)

    def summary(self) -> dict[str, int]:
        return {
            "files": self.files,
            "symbols": len(self.symbols),
            "spec_changes": sum(len(spec.changes) for spec in self.specs),
            "config_changes": len(self.config),
            "call_sites": sum(len(symbol.call_sites) for symbol in self.symbols),
        }

    def to_dict(self) -> dict[str, object]:
        return {
            "command": "review",
            "base": self.base,
            "head": self.head,
            "files": self.files,
            "symbols": [symbol.to_dict() for symbol in self.symbols],
            "specs": [spec.to_dict() for spec in self.specs],
            "config": [change.to_dict() for change in self.config],
            "unanalyzed": list(self.unanalyzed),
            "summary": self.summary(),
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_dict(), sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
