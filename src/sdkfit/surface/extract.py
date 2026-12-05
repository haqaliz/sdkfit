"""Extract the public surface of one file from its text, per language.

Text in, ``{qualified name: signature}`` out. No filesystem and no execution;
the same tree-sitter grammars the locators ship.
"""

import ast
from typing import Callable

from tree_sitter import Node

from sdkfit.locate.csharp_scan import _parser as csharp_parser
from sdkfit.locate.go_scan import _parser as go_parser
from sdkfit.locate.rust_scan import _parser as rust_parser
from sdkfit.locate.ts_scan import _parser as ts_parser

LANGUAGES = ("python", "ts", "go", "rust", "csharp")

_EXTRACTORS: dict[str, Callable[[str], dict[str, str]]] = {}


def extract_surface(text: str, language: str) -> dict[str, str]:
    """The declared public surface of one file, or ``{}`` when it cannot be parsed."""
    extractor = _EXTRACTORS.get(language)
    if extractor is None:
        raise ValueError(f"unknown surface language: {language!r}")
    return extractor(text)


def _collapsed(text: str) -> str:
    return " ".join(text.split())


def _header(node: Node, text: bytes, body_types: tuple[str, ...] = ()) -> str:
    """The declaration text up to its body, or the whole declaration for a type."""
    body = node.child_by_field_name("body")
    if body is not None and body.type in body_types:
        end = body.start_byte
    elif body is not None:
        end = body.start_byte
    else:
        end = node.end_byte
    return _collapsed(text[node.start_byte : end].decode("utf-8", errors="replace"))


# --- Python -----------------------------------------------------------------


def _python(text: str) -> dict[str, str]:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return {}
    surface: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("_"):
                surface[node.name] = _python_function(node)
        elif isinstance(node, ast.ClassDef):
            if node.name.startswith("_"):
                continue
            bases = ", ".join(ast.unparse(base) for base in node.bases)
            surface[node.name] = f"class {node.name}" + (f"({bases})" if bases else "")
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if not child.name.startswith("_"):
                        surface[f"{node.name}.{child.name}"] = _python_function(
                            child
                        )
    return surface


def _python_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    returns = f" -> {ast.unparse(node.returns)}" if node.returns is not None else ""
    return f"{prefix} {node.name}({ast.unparse(node.args)}){returns}"


# --- TypeScript / JavaScript -------------------------------------------------


def _ts(text: str) -> dict[str, str]:
    data = text.encode("utf-8")
    tree = ts_parser("typescript").parse(data)
    if tree.root_node.has_error:
        return {}
    surface: dict[str, str] = {}
    for node in tree.root_node.named_children:
        if node.type != "export_statement":
            continue
        declaration = node.child_by_field_name("declaration")
        if declaration is None:
            continue
        _ts_declaration(declaration, data, surface)
    return surface


def _ts_declaration(node: Node, data: bytes, surface: dict[str, str]) -> None:
    name = node.child_by_field_name("name")
    if node.type in {"function_declaration", "class_declaration", "interface_declaration"}:
        if name is None:
            return
        symbol = name.text.decode()
        if node.type == "function_declaration":
            surface[symbol] = f"export {_header(node, data)}"
        elif node.type == "class_declaration":
            surface[symbol] = f"export {_header(node, data)}"
            _ts_members(node, symbol, data, surface)
        else:
            surface[symbol] = "export " + _collapsed(
                data[node.start_byte : node.end_byte].decode()
            )
    elif node.type == "type_alias_declaration":
        if name is not None:
            surface[name.text.decode()] = "export " + _collapsed(
                data[node.start_byte : node.end_byte].decode()
            )
    elif node.type == "lexical_declaration":
        kind = data[node.start_byte : node.end_byte].decode().split()[0]
        for declarator in node.named_children:
            if declarator.type != "variable_declarator":
                continue
            variable = declarator.child_by_field_name("name")
            if variable is None:
                continue
            annotation = next(
                (
                    child
                    for child in declarator.named_children
                    if child.type == "type_annotation"
                ),
                None,
            )
            suffix = (
                _collapsed(data[annotation.start_byte : annotation.end_byte].decode())
                if annotation is not None
                else ""
            )
            surface[variable.text.decode()] = f"{kind} {variable.text.decode()}{suffix}"


def _ts_members(
    node: Node, owner: str, data: bytes, surface: dict[str, str]
) -> None:
    body = node.child_by_field_name("body")
    if body is None:
        return
    for member in body.named_children:
        if member.type not in {
            "method_definition",
            "public_field_definition",
            "property_declaration",
        }:
            continue
        visibility = next(
            (
                child
                for child in member.named_children
                if child.type == "accessibility_modifier"
            ),
            None,
        )
        if visibility is not None and visibility.text != b"public":
            continue
        name = member.child_by_field_name("name")
        if name is None:
            continue
        surface[f"{owner}.{name.text.decode()}"] = _header(member, data)


# --- Go ---------------------------------------------------------------------


def _go(text: str) -> dict[str, str]:
    data = text.encode("utf-8")
    tree = go_parser().parse(data)
    if tree.root_node.has_error:
        return {}
    surface: dict[str, str] = {}
    for node in tree.root_node.named_children:
        if node.type == "function_declaration":
            name = node.child_by_field_name("name")
            if name is not None and name.text[:1].isupper():
                surface[name.text.decode()] = _header(node, data)
        elif node.type == "type_declaration":
            for spec in node.named_children:
                if spec.type != "type_spec":
                    continue
                name = spec.child_by_field_name("name")
                if name is not None and name.text[:1].isupper():
                    surface[name.text.decode()] = "type " + _collapsed(
                        data[spec.start_byte : spec.end_byte].decode()
                    )
        elif node.type == "method_declaration":
            name = node.child_by_field_name("name")
            receiver = _go_receiver(node, data)
            if (
                name is not None
                and name.text[:1].isupper()
                and receiver[:1].isupper()
            ):
                surface[f"{receiver}.{name.text.decode()}"] = _header(node, data)
    return surface


def _go_receiver(node: Node, data: bytes) -> str:
    receiver = node.child_by_field_name("receiver")
    if receiver is None:
        return ""
    for child in receiver.named_children:
        if child.type != "parameter_declaration":
            continue
        type_node = child.child_by_field_name("type")
        if type_node is not None:
            return _collapsed(
                data[type_node.start_byte : type_node.end_byte].decode()
            ).lstrip("*")
    return ""


# --- Rust -------------------------------------------------------------------


def _rust(text: str) -> dict[str, str]:
    data = text.encode("utf-8")
    tree = rust_parser().parse(data)
    if tree.root_node.has_error:
        return {}
    surface: dict[str, str] = {}
    for node in tree.root_node.named_children:
        if node.type == "impl_item":
            owner = node.child_by_field_name("type")
            if owner is None:
                continue
            _rust_methods(node, owner.text.decode(), data, surface)
            continue
        if not _is_public(node, data):
            continue
        name = node.child_by_field_name("name")
        if name is not None:
            surface[name.text.decode()] = _header(node, data)
    return surface


def _rust_methods(
    node: Node, owner: str, data: bytes, surface: dict[str, str]
) -> None:
    body = node.child_by_field_name("body")
    if body is None:
        return
    for member in body.named_children:
        if member.type != "function_item" or not _is_public(member, data):
            continue
        name = member.child_by_field_name("name")
        if name is not None:
            surface[f"{owner}.{name.text.decode()}"] = _header(member, data)


def _is_public(node: Node, data: bytes) -> bool:
    return any(
        child.type == "visibility_modifier" and child.text == b"pub"
        for child in node.named_children
    )


# --- C# ---------------------------------------------------------------------


def _csharp(text: str) -> dict[str, str]:
    data = text.encode("utf-8")
    tree = csharp_parser().parse(data)
    if tree.root_node.has_error:
        return {}
    surface: dict[str, str] = {}
    _csharp_body(tree.root_node, "", data, surface)
    return surface


_CSHARP_TYPES = frozenset(
    {
        "class_declaration",
        "interface_declaration",
        "struct_declaration",
        "record_declaration",
        "enum_declaration",
    }
)
_CSHARP_MEMBERS = frozenset({"method_declaration", "property_declaration"})


def _csharp_body(
    node: Node, owner: str, data: bytes, surface: dict[str, str]
) -> None:
    for child in node.named_children:
        if child.type == "namespace_declaration":
            body = child.child_by_field_name("body")
            if body is not None:
                _csharp_body(body, owner, data, surface)
        elif child.type in _CSHARP_TYPES:
            name = child.child_by_field_name("name")
            if name is None or not _is_csharp_public(child, data):
                continue
            symbol = name.text.decode()
            qualified = f"{owner}.{symbol}" if owner else symbol
            surface[qualified] = _header(child, data)
            body = child.child_by_field_name("body")
            if body is not None:
                _csharp_body(body, qualified, data, surface)
        elif child.type in _CSHARP_MEMBERS and owner:
            if not _is_csharp_public(child, data):
                continue
            name = child.child_by_field_name("name")
            if name is not None:
                surface[f"{owner}.{name.text.decode()}"] = _header(child, data)


def _is_csharp_public(node: Node, data: bytes) -> bool:
    return any(
        child.type == "modifier" and child.text == b"public"
        for child in node.named_children
    )


_EXTRACTORS.update(
    {
        "python": _python,
        "ts": _ts,
        "go": _go,
        "rust": _rust,
        "csharp": _csharp,
    }
)
