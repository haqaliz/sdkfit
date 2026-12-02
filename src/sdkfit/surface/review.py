"""Review a branch as a surface diff: symbols, OpenAPI schema and config."""

import json
import re
import tomllib
from pathlib import Path
from xml.etree import ElementTree

from sdkfit.detect import (
    Change,
    ChangeKind,
    Location,
    SpecRefusal,
    diff,
    parse,
)
from sdkfit.locate import (
    AmbiguousGroup,
    CSharpLocateConfig,
    GoLocateConfig,
    LocateConfig,
    RustLocateConfig,
    Site,
    TsLocateConfig,
    locate,
    locate_csharp,
    locate_go,
    locate_rust,
    locate_ts,
)

from . import git
from .config import CONFIG_FILES, ConfigError, diff_config
from .extract import extract_surface
from .model import (
    ConfigChange,
    ReviewReport,
    SpecDiff,
    SymbolChange,
    SymbolKind,
)

_SURFACE = {
    ".py": "python",
    ".ts": "ts",
    ".tsx": "ts",
    ".mts": "ts",
    ".cts": "ts",
    ".js": "ts",
    ".jsx": "ts",
    ".mjs": "ts",
    ".cjs": "ts",
    ".go": "go",
    ".rs": "rust",
    ".cs": "csharp",
}
_NAMESPACE = re.compile(r"\bnamespace\s+([A-Za-z_][\w.]*)")
# A test helper or an example is not the product's API surface.
_SKIP_PARTS = frozenset(
    {"tests", "test", "testing", "examples", "docs", "scripts", "benchmarks"}
)


def _is_surface_path(path: str) -> bool:
    return not any(part in _SKIP_PARTS for part in Path(path).parts)


def review(root: str | Path, base: str, head: str = "HEAD") -> ReviewReport:
    """Read the two revisions and build the surface report; never writes."""
    root = Path(root)
    git.check_rev(root, base)
    git.check_rev(root, head)
    entries = git.changed_files(root, base, head)
    symbols: list[SymbolChange] = []
    specs: list[SpecDiff] = []
    config: list[ConfigChange] = []
    unanalyzed: list[str] = []
    for status, path in entries:
        old = "" if status == "A" else git.blob(root, base, path) or ""
        new = "" if status == "D" else git.blob(root, head, path) or ""
        language = _SURFACE.get(Path(path).suffix)
        if language is not None:
            if _is_surface_path(path):
                symbols.extend(_symbol_changes(root, language, path, old, new))
        elif Path(path).name in CONFIG_FILES:
            try:
                config.extend(diff_config(path, old, new))
            except ConfigError as error:
                unanalyzed.append(str(error))
        else:
            spec = _spec_diff(path, old, new)
            if spec is not None:
                specs.append(spec)
    return ReviewReport(
        base=base,
        head=head,
        files=len(entries),
        symbols=tuple(sorted(symbols, key=lambda item: (item.path, item.symbol))),
        specs=tuple(sorted(specs, key=lambda item: item.path)),
        config=tuple(sorted(config, key=lambda item: (item.path, item.key))),
        unanalyzed=tuple(unanalyzed),
    )


def _symbol_changes(
    root: Path, language: str, path: str, old: str, new: str
) -> list[SymbolChange]:
    old_surface = extract_surface(old, language) if old.strip() else {}
    new_surface = extract_surface(new, language) if new.strip() else {}
    if not old_surface and not new_surface:
        return []
    package = _package(root, language, path, new)
    changes: list[SymbolChange] = []
    for name in sorted(set(old_surface) | set(new_surface)):
        before = old_surface.get(name)
        after = new_surface.get(name)
        if before == after:
            continue
        if name not in new_surface:
            kind = SymbolKind.REMOVED
        elif name not in old_surface:
            kind = SymbolKind.ADDED
        else:
            kind = SymbolKind.SIGNATURE_CHANGED
        sites, groups = (
            ((), ())
            if kind is SymbolKind.ADDED
            else _call_sites(root, language, path, name, package)
        )
        changes.append(
            SymbolChange(
                kind=kind,
                language=language,
                path=path,
                symbol=name,
                before=before,
                after=after,
                call_sites=sites,
                ambiguous=groups,
            )
        )
    return changes


def _call_sites(
    root: Path, language: str, path: str, symbol: str, package: str | None
) -> tuple[tuple[Site, ...], tuple[AmbiguousGroup, ...]]:
    if package is None:
        return (), ()
    chains = [symbol]
    if "." not in symbol:
        hint = _module_hint(path, package, language)
        if hint:
            chains.append(f"{hint}.{symbol}")
    certain: dict[tuple, Site] = {}
    groups: dict[tuple[str, str], list[Site]] = {}
    for chain in chains:
        config = _locate_config(language, package, chain)
        if config is None:
            return (), ()
        result = _LOCATORS[language](_synthetic_change(), root, config)
        for site in result.certain:
            certain[_site_key(site)] = site
        for group in result.ambiguous:
            groups.setdefault(
                (group.reason.value, group.symbol), []
            ).extend(group.candidates)
    merged_groups = tuple(
        AmbiguousGroup(reason, symbol, _unique(candidates))
        for (reason, symbol), candidates in sorted(groups.items())
    )
    return tuple(certain[key] for key in sorted(certain)), merged_groups


def _synthetic_change() -> Change:
    """The shipped component query, mapped to one symbol chain at a time."""
    return Change(
        ChangeKind.ENDPOINT_REMOVED,
        Location("#/_sdkfit", method="get", path="/_sdkfit"),
    )


def _locate_config(language: str, package: str, chain: str):
    operations = {"GET /_sdkfit": chain}
    if language == "python":
        return LocateConfig(sdk_package=package, operations=operations)
    if language == "ts":
        return TsLocateConfig(sdk_package=package, operations=operations)
    if language == "go":
        return GoLocateConfig(
            sdk_package=package,
            package_name=package.rsplit("/", 1)[-1],
            operations=operations,
        )
    if language == "rust":
        return RustLocateConfig(sdk_package=package, operations=operations)
    if language == "csharp":
        return CSharpLocateConfig(sdk_package=package, operations=operations)
    return None


_LOCATORS = {
    "python": locate,
    "ts": locate_ts,
    "go": locate_go,
    "rust": locate_rust,
    "csharp": locate_csharp,
}


def _site_key(site: Site) -> tuple:
    return (site.path, site.line, site.column, site.symbol, site.shape.value)


def _unique(sites: list[Site]) -> tuple[Site, ...]:
    seen = {_site_key(site): site for site in sites}
    return tuple(seen[key] for key in sorted(seen))


def _module_hint(path: str, package: str, language: str) -> str:
    if language != "python":
        return ""
    parts = list(Path(path).with_suffix("").parts)
    if parts and parts[0] == "src":
        parts = parts[1:]
    root = package.split(".")[0]
    if parts and parts[0] == root:
        parts = parts[1:]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _package(
    root: Path, language: str, path: str, text: str
) -> str | None:
    try:
        if language == "python":
            return _pyproject_name(root) or _package_directory(root)
        if language == "ts":
            return _json_name(root / "package.json")
        if language == "go":
            return _go_module(root)
        if language == "rust":
            return _cargo_name(root)
        if language == "csharp":
            return _csharp_namespace(root, text)
    except (OSError, ValueError, json.JSONDecodeError, tomllib.TOMLDecodeError):
        return None
    return None


def _pyproject_name(root: Path) -> str | None:
    path = root / "pyproject.toml"
    if not path.is_file():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    name = (data.get("project") or {}).get("name")
    return name.replace("-", "_") if isinstance(name, str) and name else None


def _package_directory(root: Path) -> str | None:
    for pattern in ("src/*/__init__.py", "*/__init__.py"):
        for candidate in sorted(root.glob(pattern)):
            name = candidate.parent.name
            if name not in {"tests", "test", "examples"}:
                return name
    return None


def _json_name(path: Path) -> str | None:
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    name = data.get("name")
    return name if isinstance(name, str) and name else None


def _go_module(root: Path) -> str | None:
    path = root / "go.mod"
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("module "):
            return line[len("module ") :].strip()
    return None


def _cargo_name(root: Path) -> str | None:
    path = root / "Cargo.toml"
    if not path.is_file():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    name = (data.get("package") or {}).get("name")
    return name.replace("-", "_") if isinstance(name, str) and name else None


def _csharp_namespace(root: Path, text: str) -> str | None:
    for project in sorted(root.rglob("*.csproj")):
        try:
            namespace = ElementTree.parse(project).find(".//RootNamespace")
        except (ElementTree.ParseError, OSError):
            continue
        if namespace is not None and namespace.text:
            return namespace.text
    match = _NAMESPACE.search(text)
    return match.group(1) if match else None


def _spec_diff(path: str, old: str, new: str) -> SpecDiff | None:
    old_document = _openapi(old, path)
    new_document = _openapi(new, path)
    if old_document is None and new_document is None:
        return None
    if old_document is None:
        old_document = _empty_spec(new_document)
    if new_document is None:
        new_document = _empty_spec(old_document)
    result = diff(old_document, new_document)
    if not result.changes and not result.unanalyzed:
        return None
    return SpecDiff(path, result.changes, result.unanalyzed)


def _openapi(text: str, path: str) -> dict | None:
    if not text.strip():
        return None
    try:
        return parse(text, path)
    except SpecRefusal:
        return None


def _empty_spec(document: dict | None) -> dict:
    version = document.get("openapi") if isinstance(document, dict) else None
    return {"openapi": version or "3.0.0", "paths": {}}
