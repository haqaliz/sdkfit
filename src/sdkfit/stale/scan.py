"""Run a ruleset against a repository and build the stale report."""

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from sdkfit.locate.result import Site, SiteShape
from sdkfit.locate.scan import Hit, ScanResult, _modules, scan
from sdkfit.locate.ts_scan import scan_ts

from .rule import Ecosystem, RuleShape, StaleRule
from .swift_scan import scan_swift

_NEW = re.compile(r"\bnew\s*$")


@dataclass(frozen=True, slots=True)
class StaleFinding:
    """Certain sites for one rule, plus the unrooted candidates it did not claim."""

    rule: StaleRule
    sites: tuple[Site, ...]
    ambiguous: tuple[Site, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "rule": self.rule.to_dict(),
            "sites": [site.to_dict() for site in self.sites],
            "ambiguous": [site.to_dict() for site in self.ambiguous],
        }


@dataclass(frozen=True, slots=True)
class StaleReport:
    """The rules checked and the findings with at least one certain site."""

    rules_checked: int
    findings: tuple[StaleFinding, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "command": "stale",
            "rules": self.rules_checked,
            "findings": [finding.to_dict() for finding in self.findings],
            "summary": {
                "rules": self.rules_checked,
                "findings": len(self.findings),
                "sites": sum(len(finding.sites) for finding in self.findings),
                "ambiguous": sum(
                    len(finding.ambiguous) for finding in self.findings
                ),
            },
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_dict(), sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )


def scan_stale(
    root: str | Path, rules: Sequence[StaleRule]
) -> StaleReport:
    """Scan ``root`` for every rule, reusing the shipped locators by ecosystem."""
    root = Path(root)
    python_scans = {
        module: scan(root, module)
        for module in _modules_for(rules, Ecosystem.PYTHON, RuleShape.IMPORT)
    }
    ts_scans = {
        module: scan_ts(root, module)
        for module in _modules_for(rules, Ecosystem.TS, None)
        | _modules_for(rules, Ecosystem.VUE, None)
    }
    swift_scans = {
        module: scan_swift(root, module, tuple(swift_rules))
        for module, swift_rules in _swift_groups(rules).items()
    }

    findings: list[StaleFinding] = []
    for rule in rules:
        if rule.ecosystem is Ecosystem.PYTHON:
            certain, ambiguous = _python_sites(root, rule, python_scans)
        elif rule.ecosystem in (Ecosystem.TS, Ecosystem.VUE):
            certain, ambiguous = _locator_sites(rule, ts_scans.get(rule.module))
        elif rule.ecosystem is Ecosystem.SWIFT:
            certain, ambiguous = _locator_sites(rule, swift_scans.get(rule.module))
        else:  # pragma: no cover - the loader rejects unknown ecosystems
            continue
        if certain:
            findings.append(
                StaleFinding(
                    rule=rule,
                    sites=_sorted(certain),
                    ambiguous=_sorted(_without(ambiguous, certain)),
                )
            )
    return StaleReport(
        rules_checked=len(rules),
        findings=tuple(sorted(findings, key=lambda finding: finding.rule.id)),
    )


def _modules_for(
    rules: Sequence[StaleRule], ecosystem: Ecosystem, excluded: RuleShape | None
) -> set[str]:
    return {
        rule.module
        for rule in rules
        if rule.ecosystem is ecosystem
        and (excluded is None or rule.shape is not excluded)
    }


def _swift_groups(
    rules: Sequence[StaleRule],
) -> dict[str, list[StaleRule]]:
    groups: dict[str, list[StaleRule]] = {}
    for rule in rules:
        if rule.ecosystem is Ecosystem.SWIFT:
            groups.setdefault(rule.module, []).append(rule)
    return groups


def _python_sites(
    root: Path,
    rule: StaleRule,
    scans: dict[str, ScanResult],
) -> tuple[list[Site], list[Site]]:
    if rule.shape is RuleShape.IMPORT:
        return _import_sites(root, rule.module, rule.symbol), []
    return _locator_sites(rule, scans.get(rule.module))


def _locator_sites(
    rule: StaleRule, scan_result: ScanResult | None
) -> tuple[list[Site], list[Site]]:
    if scan_result is None:
        return [], []
    certain: list[Site] = []
    ambiguous: list[Site] = []
    for hit in scan_result.hits:
        if not _symbol_ok(rule, hit):
            continue
        if not _shape_ok(rule, hit):
            continue
        if hit.rooted and _chain_ok(rule, hit):
            certain.append(_site(hit))
        elif not hit.rooted:
            ambiguous.append(_site(hit))
    return certain, ambiguous


def _symbol_ok(rule: StaleRule, hit: Hit) -> bool:
    """The leaf matches, or an attribute rule's chain prefixes the observed chain."""
    if rule.shape is not RuleShape.ATTRIBUTE:
        return hit.symbol == rule.symbol
    chain = ".".join(hit.chain)
    return chain == rule.chain or chain.startswith(f"{rule.chain}.")


def _shape_ok(rule: StaleRule, hit: Hit) -> bool:
    if rule.shape is RuleShape.CALL:
        return hit.shape is SiteShape.CALL
    if rule.shape in (RuleShape.TYPE, RuleShape.ATTRIBUTE):
        return hit.shape is SiteShape.ATTRIBUTE
    if rule.shape is RuleShape.NEW:
        return hit.shape is SiteShape.CALL and _is_new(hit)
    return False


def _is_new(hit: Hit) -> bool:
    if not hit.line_text:
        return False
    prefix = hit.line_text[: hit.column - 1]
    return _NEW.search(prefix) is not None


def _chain_ok(rule: StaleRule, hit: Hit) -> bool:
    chain = ".".join(hit.chain)
    if rule.shape is RuleShape.ATTRIBUTE:
        # ``Vue.prototype.$http`` is a use of ``Vue.prototype``.
        return chain == rule.chain or chain.startswith(f"{rule.chain}.")
    return chain == rule.chain


def _import_sites(root: Path, module: str, symbol: str) -> list[Site]:
    sites: list[Site] = []
    for path in _modules(root):
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
            tree = ast.parse(text, filename=rel)
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
            continue
        lines = text.split("\n")
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.level or node.module != module:
                    continue
                aliases = [alias for alias in node.names if alias.name == symbol]
            elif isinstance(node, ast.Import):
                aliases = [
                    alias
                    for alias in node.names
                    if alias.name == f"{module}.{symbol}"
                ]
            else:
                continue
            for alias in aliases:
                line = alias.lineno
                column = alias.col_offset + 1
                sites.append(
                    Site(
                        rel,
                        line,
                        column,
                        SiteShape.ATTRIBUTE,
                        symbol,
                        lines[line - 1],
                    )
                )
    return sites


def _site(hit: Hit) -> Site:
    return Site(hit.path, hit.line, hit.column, hit.shape, hit.symbol, hit.line_text)


def _sorted(sites: Iterable[Site]) -> tuple[Site, ...]:
    unique = {
        (site.path, site.line, site.column, site.symbol, site.shape.value): site
        for site in sites
    }
    return tuple(unique[key] for key in sorted(unique))


def _without(sites: Iterable[Site], certain: Iterable[Site]) -> list[Site]:
    claimed = {
        (site.path, site.line, site.column, site.symbol, site.shape.value)
        for site in certain
    }
    return [
        site
        for site in sites
        if (site.path, site.line, site.column, site.symbol, site.shape.value)
        not in claimed
    ]
