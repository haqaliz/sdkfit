"""Read-only lexical scan for deprecated Swift names rooted by an import.

No Swift toolchain and no tree-sitter grammar: the scanner strips comments and
strings, tokenizes identifiers, and reports every reference to a rule symbol in
a file that imports the rule's module. Everything it cannot see through (macro
expansion, interpolation, type inference) yields no site, never a guess.
"""

from pathlib import Path
from typing import Sequence

from sdkfit.locate.result import SiteShape
from sdkfit.locate.scan import Hit, ScanResult

from .rule import RuleShape, StaleRule

_SKIP_DIRECTORIES = frozenset(
    {".build", "Pods", "Carthage", "DerivedData", "node_modules", "build", "dist"}
)
_IMPORT_KINDS = frozenset(
    {"struct", "class", "enum", "protocol", "func", "var", "let", "typealias"}
)


class _Token:
    __slots__ = ("text", "line", "column", "kind")

    def __init__(self, text: str, line: int, column: int, kind: str) -> None:
        self.text = text
        self.line = line
        self.column = column
        self.kind = kind


def scan_swift(
    root: str | Path, module: str, rules: Sequence[StaleRule]
) -> ScanResult:
    """Tokenize ``root`` and report hits for the given rules, rooted by ``module``."""
    by_symbol: dict[str, list[StaleRule]] = {}
    for rule in rules:
        by_symbol.setdefault(rule.symbol, []).append(rule)
    modules: list[str] = []
    hits: list[Hit] = []
    for path in _swift_files(Path(root)):
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        tokens = _tokens(text)
        imports = _imports(tokens)
        rooted = module in imports
        if rooted:
            modules.append(rel)
        hits.extend(_hits(rel, text, tokens, rooted, by_symbol))
    return ScanResult(modules=tuple(modules), hits=tuple(hits))


def _swift_files(root: Path) -> list[Path]:
    found = []
    for path in root.rglob("*.swift"):
        directories = path.relative_to(root).parts[:-1]
        if any(
            directory in _SKIP_DIRECTORIES or directory.startswith(".")
            for directory in directories
        ):
            continue
        found.append(path)
    return sorted(found)


def _tokens(text: str) -> list[_Token]:
    """Identifiers and structural punctuation, with comments and strings dropped."""
    tokens: list[_Token] = []
    line = 1
    column = 1
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        if char == "\n":
            line += 1
            column = 1
            index += 1
        elif char in " \t\r":
            column += 1
            index += 1
        elif text.startswith("//", index):
            while index < length and text[index] != "\n":
                index += 1
                column += 1
        elif text.startswith("/*", index):
            depth = 1
            index += 2
            column += 2
            while index < length and depth:
                if text.startswith("/*", index):
                    depth += 1
                    index += 2
                    column += 2
                elif text.startswith("*/", index):
                    depth -= 1
                    index += 2
                    column += 2
                elif text[index] == "\n":
                    line += 1
                    column = 1
                    index += 1
                else:
                    index += 1
                    column += 1
        elif text.startswith('"""', index):
            index += 3
            column += 3
            while index < length and not text.startswith('"""', index):
                if text[index] == "\n":
                    line += 1
                    column = 1
                else:
                    column += 1
                index += 1
            index = min(index + 3, length)
            column += 3
        elif char == '"':
            index += 1
            column += 1
            while index < length and text[index] != '"':
                if text[index] == "\\" and index + 1 < length:
                    index += 2
                    column += 2
                elif text[index] == "\n":
                    line += 1
                    column = 1
                    index += 1
                else:
                    index += 1
                    column += 1
            index = min(index + 1, length)
            column += 1
        elif char.isalpha() or char == "_":
            start = index
            start_column = column
            while index < length and (text[index].isalnum() or text[index] == "_"):
                index += 1
                column += 1
            tokens.append(_Token(text[start:index], line, start_column, "ident"))
        elif char in ".(){}[],:;@<>":
            tokens.append(_Token(char, line, column, "punct"))
            index += 1
            column += 1
        else:
            index += 1
            column += 1
    return tokens


def _imports(tokens: Sequence[_Token]) -> set[str]:
    imports: set[str] = set()
    for index, token in enumerate(tokens):
        if token.kind != "ident" or token.text != "import":
            continue
        for following in tokens[index + 1 :]:
            if following.kind != "ident":
                break
            if following.text in _IMPORT_KINDS:
                continue
            imports.add(following.text)
            break
    return imports


def _hits(
    rel: str,
    text: str,
    tokens: Sequence[_Token],
    rooted: bool,
    by_symbol: dict[str, list[StaleRule]],
) -> list[Hit]:
    lines = text.split("\n")
    hits: list[Hit] = []
    for index, token in enumerate(tokens):
        if token.kind != "ident" or token.text not in by_symbol:
            continue
        previous = tokens[index - 1].text if index else ""
        calls = index + 1 < len(tokens) and tokens[index + 1].text == "("
        labels = _labels(tokens, index + 1) if calls else frozenset()
        for rule in by_symbol[token.text]:
            shape = _shape(rule, previous, calls, labels)
            if shape is None:
                continue
            hits.append(
                Hit(
                    rel,
                    token.line,
                    token.column,
                    shape,
                    token.text,
                    (token.text,),
                    rooted,
                    lines[token.line - 1],
                )
            )
    return hits


def _shape(
    rule: StaleRule,
    previous: str,
    calls: bool,
    labels: frozenset[str],
) -> SiteShape | None:
    """The site shape when this token matches the rule, else ``None``."""
    if rule.shape is RuleShape.TYPE:
        return None if previous == "." else SiteShape.ATTRIBUTE
    if rule.shape is RuleShape.CALL:
        if not calls or any(label not in labels for label in rule.labels):
            return None
        return SiteShape.CALL
    if rule.shape is RuleShape.ATTRIBUTE:
        return SiteShape.ATTRIBUTE
    # ``import`` and ``new`` are not Swift shapes; no site rather than a guess.
    return None


def _labels(tokens: Sequence[_Token], open_index: int) -> frozenset[str]:
    """Top-level ``label:`` tokens inside the call's parentheses."""
    labels: set[str] = set()
    depth = 0
    for index in range(open_index, len(tokens)):
        text = tokens[index].text
        if text == "(":
            depth += 1
        elif text == ")":
            depth -= 1
            if depth == 0:
                break
        elif (
            depth == 1
            and tokens[index].kind == "ident"
            and index + 1 < len(tokens)
            and tokens[index + 1].text == ":"
        ):
            labels.add(text)
    return frozenset(labels)
