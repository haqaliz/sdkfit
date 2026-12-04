"""The branch surface review over real temporary git repositories."""

import json
import subprocess

from sdkfit.detect import ChangeKind
from sdkfit.surface.review import review


def git(root, *args):
    completed = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True
    )
    assert completed.returncode == 0, completed.stderr
    return completed.stdout


def write(root, files):
    for name, text in files.items():
        path = root / name
        if text is None:
            if path.exists():
                path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def init(root, files):
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    return git(root, "rev-parse", "HEAD").strip()


def commit(root, files, message="change"):
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


def test_a_removed_python_symbol_reports_the_remaining_call_sites(tmp_path):
    base = init(
        tmp_path,
        {
            "pyproject.toml": '[project]\nname = "shop"\n',
            "shop/__init__.py": "",
            "shop/api.py": "def charge(amount: int) -> str:\n    return str(amount)\n",
            "shop/app.py": "from shop.api import charge\n"
            "\n"
            "\n"
            "def run():\n"
            "    return charge(1)\n",
        },
    )
    head = commit(tmp_path, {"shop/api.py": "pass\n"}, "remove charge")

    report = review(tmp_path, base, head)

    removed = [symbol for symbol in report.symbols if symbol.kind == "symbol_removed"]
    assert [(symbol.symbol, symbol.path) for symbol in removed] == [
        ("charge", "shop/api.py")
    ]
    assert [(site.path, site.line) for site in removed[0].call_sites] == [
        ("shop/app.py", 5)
    ]


def test_a_relative_import_is_not_claimed(tmp_path):
    base = init(
        tmp_path,
        {
            "pyproject.toml": '[project]\nname = "shop"\n',
            "shop/__init__.py": "",
            "shop/api.py": "def charge(amount: int) -> str:\n    return str(amount)\n",
            "shop/relative.py": "from .api import charge\n\n\ndef run():\n    return charge(1)\n",
        },
    )
    head = commit(tmp_path, {"shop/api.py": "pass\n"}, "remove charge")

    report = review(tmp_path, base, head)

    removed = [symbol for symbol in report.symbols if symbol.kind == "symbol_removed"]
    assert removed[0].call_sites == ()
    assert removed[0].ambiguous == ()


def test_a_ts_signature_change_reports_before_after_and_call_sites(tmp_path):
    base = init(
        tmp_path,
        {
            "package.json": '{"name": "shop"}',
            "src/greet.ts": "export function greet(name: string): string { return name; }\n",
            "src/app.ts": 'import { greet } from "shop";\n\ngreet("x");\n',
        },
    )
    head = commit(
        tmp_path,
        {
            "src/greet.ts": "export function greet(name: number): string { return String(name); }\n"
        },
        "change the parameter",
    )

    report = review(tmp_path, base, head)

    (changed,) = report.symbols
    assert changed.kind == "signature_changed"
    assert changed.symbol == "greet"
    assert "name: string" in changed.before
    assert "name: number" in changed.after
    assert [(site.path, site.line) for site in changed.call_sites] == [
        ("src/app.ts", 3)
    ]


def test_an_openapi_change_reuses_the_typed_diff(tmp_path):
    base = init(
        tmp_path,
        {
            "openapi.yaml": "openapi: 3.0.3\n"
            "info: {title: Shop, version: '1'}\n"
            "paths:\n"
            "  /users:\n"
            "    get:\n"
            "      responses:\n"
            "        '200':\n"
            "          description: ok\n"
            "          content:\n"
            "            application/json:\n"
            "              schema:\n"
            "                type: object\n"
            "                properties:\n"
            "                  id: {type: string}\n"
            "                  amount: {type: integer}\n",
        },
    )
    head = commit(
        tmp_path,
        {
            "openapi.yaml": "openapi: 3.0.3\n"
            "info: {title: Shop, version: '1'}\n"
            "paths:\n"
            "  /users:\n"
            "    get:\n"
            "      responses:\n"
            "        '200':\n"
            "          description: ok\n"
            "          content:\n"
            "            application/json:\n"
            "              schema:\n"
            "                type: object\n"
            "                properties:\n"
            "                  id: {type: string}\n",
        },
        "remove amount",
    )

    report = review(tmp_path, base, head)

    (spec,) = report.specs
    assert spec.path == "openapi.yaml"
    assert [change.kind for change in spec.changes] == [
        ChangeKind.PROPERTY_REMOVED
    ]
    assert spec.changes[0].before["name"] == "amount"
    assert spec.changes[0].before["type"] == "integer"


def test_config_changes_are_reported(tmp_path):
    base = init(
        tmp_path,
        {
            "pyproject.toml": '[project]\nname = "shop"\ndependencies = ["requests>=2"]\n',
            "package.json": '{"name": "shop", "dependencies": {"left-pad": "^1"}}',
        },
    )
    head = commit(
        tmp_path,
        {
            "pyproject.toml": '[project]\nname = "shop"\ndependencies = ["requests>=2", "httpx>=0.27"]\n',
            "package.json": '{"name": "shop", "dependencies": {"lodash": "^4"}}',
        },
        "dependencies",
    )

    report = review(tmp_path, base, head)

    by_path = {}
    for change in report.config:
        by_path.setdefault(change.path, []).append(change)
    assert by_path["package.json"][0].key == "dependencies.left-pad"
    assert by_path["package.json"][0].before == "^1"
    assert (
        "httpx>=0.27"
        in by_path["pyproject.toml"][0].after
    )


def test_go_rust_and_csharp_public_additions_are_reported(tmp_path):
    base = init(
        tmp_path,
        {
            "go.mod": "module example.com/shop\n",
            "pkg/shop.go": "package shop\n\nfunc Old() {}\n",
            "src/lib.rs": "pub fn old() {}\n",
            "src/Client.cs": "namespace Shop { public class Old { } }\n",
        },
    )
    head = commit(
        tmp_path,
        {
            "pkg/shop.go": "package shop\n\nfunc Old() {}\n\nfunc New() {}\n",
            "src/lib.rs": "pub fn old() {}\n\npub fn new_thing() {}\n",
            "src/Client.cs": "namespace Shop { public class Old { } public class NewThing { } }\n",
        },
        "add surface",
    )

    report = review(tmp_path, base, head)

    added = {(symbol.language, symbol.symbol) for symbol in report.symbols}
    assert ("go", "New") in added
    assert ("rust", "new_thing") in added
    assert ("csharp", "NewThing") in added


def test_test_helpers_are_not_the_public_surface(tmp_path):
    base = init(
        tmp_path,
        {
            "src/lib.ts": "export function greet(name: string): string { return name; }\n",
            "tests/test_lib.py": "def helper():\n    pass\n",
        },
    )
    head = commit(
        tmp_path,
        {
            "tests/test_lib.py": "def helper():\n    pass\n\n\ndef new_helper():\n    pass\n",
            "scripts/release.py": "def publish():\n    pass\n",
        },
        "test and script helpers",
    )

    report = review(tmp_path, base, head)

    assert report.symbols == ()


def test_the_json_is_byte_stable_and_read_only(tmp_path):
    base = init(
        tmp_path,
        {
            "package.json": '{"name": "shop"}',
            "src/greet.ts": "export function greet(name: string): string { return name; }\n",
        },
    )
    head = commit(
        tmp_path,
        {"src/greet.ts": "export function greet(name: number): string { return String(name); }\n"},
        "change",
    )
    before = git(tmp_path, "status", "--porcelain")

    first = review(tmp_path, base, head).to_json()
    second = review(tmp_path, base, head).to_json()
    after = git(tmp_path, "status", "--porcelain")

    assert first == second
    assert before == after
    assert json.loads(first)["command"] == "review"
