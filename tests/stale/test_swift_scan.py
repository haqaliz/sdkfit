"""The Swift lexical scanner: imports root names, comments and strings never do."""

from sdkfit.locate import SiteShape
from sdkfit.stale.rule import Ecosystem, RuleShape, StaleRule
from sdkfit.stale.swift_scan import scan_swift


def a_repo(tmp_path, files):
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def a_rule(symbol, shape, labels=()):
    return StaleRule(
        id=f"rule-{symbol}",
        ecosystem=Ecosystem.SWIFT,
        module="SwiftUI",
        symbol=symbol,
        chain=symbol,
        shape=shape,
        title="deprecated",
        replacement="use the new one",
        labels=labels,
    )


NAVIGATION = a_rule("NavigationView", RuleShape.TYPE)
FOREGROUND = a_rule("foregroundColor", RuleShape.CALL)
ONCHANGE = a_rule("onChange", RuleShape.CALL, ("of", "perform"))


def test_a_type_use_is_rooted_by_the_import(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "App.swift": "import SwiftUI\n"
            "\n"
            "struct Root: View {\n"
            "    var body: some View {\n"
            "        NavigationView { Text(\"hi\") }\n"
            "    }\n"
            "}\n"
        },
    )

    result = scan_swift(repo, "SwiftUI", [NAVIGATION])

    assert result.modules == ("App.swift",)
    assert [(hit.line, hit.column, hit.shape, hit.symbol) for hit in result.hits] == [
        (5, 9, SiteShape.ATTRIBUTE, "NavigationView")
    ]
    assert result.hits[0].rooted
    assert result.hits[0].chain == ("NavigationView",)


def test_member_calls_are_hits_with_their_labels(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "View.swift": "import SwiftUI\n"
            "\n"
            "struct Card: View {\n"
            "    @State private var name = \"\"\n"
            "    var body: some View {\n"
            "        Text(name)\n"
            "            .foregroundColor(.red)\n"
            "            .onChange(of: name, perform: { _ in })\n"
            "    }\n"
            "}\n"
        },
    )

    result = scan_swift(repo, "SwiftUI", [FOREGROUND, ONCHANGE])

    assert [(hit.line, hit.column, hit.symbol) for hit in result.hits] == [
        (7, 14, "foregroundColor"),
        (8, 14, "onChange"),
    ]
    assert all(hit.shape is SiteShape.CALL and hit.rooted for hit in result.hits)


def test_a_call_without_the_required_labels_is_not_a_hit(tmp_path):
    repo = a_repo(
        tmp_path,
        {"View.swift": "import SwiftUI\n.onChange { _ in }\n"},
    )

    result = scan_swift(repo, "SwiftUI", [ONCHANGE])

    assert result.hits == ()
    assert result.modules == ("View.swift",)


def test_a_file_without_the_import_is_unrooted(tmp_path):
    repo = a_repo(
        tmp_path,
        {"Legacy.swift": "import Foundation\nlet view = NavigationView()\n"},
    )

    result = scan_swift(repo, "SwiftUI", [NAVIGATION])

    assert result.modules == ()
    assert [(hit.line, hit.rooted) for hit in result.hits] == [(2, False)]


def test_comments_and_strings_are_ignored(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "Notes.swift": "import SwiftUI\n"
            "// NavigationView is deprecated\n"
            "/* .foregroundColor(.red)\n"
            "   .onChange(of: x) { _ in } */\n"
            "let text = \"NavigationView .foregroundColor(.red)\"\n"
            "let multiline = \"\"\"\n"
            "NavigationView\n"
            "\"\"\"\n"
        },
    )

    result = scan_swift(repo, "SwiftUI", [NAVIGATION, FOREGROUND, ONCHANGE])

    assert result.hits == ()


def test_declaring_the_name_is_a_reference_too(tmp_path):
    # Documented limit: the scanner is lexical, so a local type with the same name
    # in a SwiftUI file is reported. The report is a flag, not a patch.
    repo = a_repo(
        tmp_path,
        {"Local.swift": "import SwiftUI\nstruct NavigationView {}\n"},
    )

    result = scan_swift(repo, "SwiftUI", [NAVIGATION])

    assert [hit.line for hit in result.hits] == [2]


def test_an_unreadable_file_is_skipped(tmp_path):
    repo = a_repo(tmp_path, {"Good.swift": "import SwiftUI\nNavigationView {}\n"})
    (repo / "Bad.swift").write_bytes(b"import SwiftUI\n\xff\xfe\n")

    result = scan_swift(repo, "SwiftUI", [NAVIGATION])

    assert [hit.path for hit in result.hits] == ["Good.swift"]
