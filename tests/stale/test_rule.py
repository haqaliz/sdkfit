"""The rule contract: bundled rulesets load, custom rules append, bad input is named."""

import pytest

from sdkfit.stale.rule import (
    Ecosystem,
    RuleError,
    RuleShape,
    bundled_rules,
    combine_rules,
    load_rules,
)


def a_ruleset(tmp_path, name, text):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# Spec AC4: the shipped rules cover all three ecosystems named by the milestone.
def test_bundled_rules_cover_the_three_ecosystems():
    rules = bundled_rules()

    assert {rule.ecosystem for rule in rules} == {
        Ecosystem.PYTHON,
        Ecosystem.VUE,
        Ecosystem.SWIFT,
    }
    assert len({rule.id for rule in rules}) == len(rules)
    assert any(rule.module == "SwiftUI" for rule in rules)
    assert any(rule.module == "fastapi" for rule in rules)
    assert any(rule.module == "vue" for rule in rules)


def test_a_minimal_rule_defaults_chain_to_symbol(tmp_path):
    path = a_ruleset(
        tmp_path,
        "rules.yaml",
        "ecosystem: python\n"
        "rules:\n"
        "  - id: pydantic-validator\n"
        "    module: pydantic\n"
        "    symbol: validator\n"
        "    shape: call\n"
        "    title: validator is deprecated\n"
        "    replacement: Use field_validator.\n"
        "    since: Pydantic 2.0\n",
    )

    rule, = load_rules([path])

    assert rule.chain == "validator"
    assert rule.severity == "warning"
    assert rule.labels == ()


def test_a_rule_keeps_an_explicit_chain_and_labels(tmp_path):
    path = a_ruleset(
        tmp_path,
        "rules.yaml",
        "ecosystem: swift\n"
        "rules:\n"
        "  - id: swiftui-onchange-perform\n"
        "    module: SwiftUI\n"
        "    symbol: onChange\n"
        "    chain: onChange\n"
        "    shape: call\n"
        "    labels: [of, perform]\n"
        "    title: onChange(of:perform:) is deprecated\n"
        "    replacement: Use the two-parameter onChange.\n"
        "    since: iOS 17.0\n"
        "    severity: error\n"
        "    docs: https://example.test/onchange\n",
    )

    rule, = load_rules([path])

    assert rule.chain == "onChange"
    assert rule.labels == ("of", "perform")
    assert rule.severity == "error"
    assert rule.docs == "https://example.test/onchange"


# Spec AC4: duplicate ids across files are a named error.
def test_duplicate_ids_across_files_are_refused(tmp_path):
    first = a_ruleset(
        tmp_path,
        "a.yaml",
        "ecosystem: python\n"
        "rules:\n"
        "  - {id: same, module: pydantic, symbol: validator, shape: call, "
        "title: t, replacement: r}\n",
    )
    second = a_ruleset(
        tmp_path,
        "b.yaml",
        "ecosystem: python\n"
        "rules:\n"
        "  - {id: same, module: fastapi, symbol: on_event, shape: call, "
        "title: t, replacement: r}\n",
    )

    with pytest.raises(RuleError, match="duplicate rule id 'same'"):
        load_rules([first, second])


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("ecosystem: cobol\nrules: []\n", "unknown ecosystem 'cobol'"),
        (
            "ecosystem: python\n"
            "rules:\n"
            "  - {id: x, module: pydantic, symbol: validator, shape: bad, "
            "title: t, replacement: r}\n",
            "unknown shape 'bad'",
        ),
        (
            "ecosystem: python\n"
            "rules:\n"
            "  - {id: '', module: pydantic, symbol: validator, shape: call, "
            "title: t, replacement: r}\n",
            "rule id must be a non-empty string",
        ),
        (
            "ecosystem: python\n"
            "rules:\n"
            "  - {id: x, module: pydantic, symbol: validator, shape: call, "
            "title: '', replacement: r}\n",
            "rule 'x': title must be a non-empty string",
        ),
        (
            "ecosystem: swift\n"
            "rules:\n"
            "  - {id: x, module: SwiftUI, symbol: onChange, shape: call, "
            "labels: [of, 3], title: t, replacement: r}\n",
            "rule 'x': labels must be non-empty strings",
        ),
    ],
)
def test_bad_rules_are_named(tmp_path, text, message):
    path = a_ruleset(tmp_path, "bad.yaml", text)

    with pytest.raises(RuleError, match=message):
        load_rules([path])


def test_a_missing_file_is_named(tmp_path):
    with pytest.raises(RuleError, match="ruleset"):
        load_rules([tmp_path / "absent.yaml"])


def test_combining_groups_refuses_a_collision(tmp_path):
    path = a_ruleset(
        tmp_path,
        "rules.yaml",
        "ecosystem: python\n"
        "rules:\n"
        "  - {id: one, module: pydantic, symbol: validator, shape: call, "
        "title: t, replacement: r}\n",
    )
    rule, = load_rules([path])

    with pytest.raises(RuleError, match="duplicate rule id 'one'"):
        combine_rules([rule], [rule])


def test_a_directory_of_rulesets_is_read(tmp_path):
    a_ruleset(
        tmp_path,
        "rules/one.yaml",
        "ecosystem: python\n"
        "rules:\n"
        "  - {id: one, module: pydantic, symbol: validator, shape: call, "
        "title: t, replacement: r}\n",
    )
    a_ruleset(
        tmp_path,
        "rules/two.yaml",
        "ecosystem: vue\n"
        "rules:\n"
        "  - {id: two, module: vue, symbol: filter, shape: call, "
        "title: t, replacement: r}\n",
    )

    rules = load_rules([tmp_path / "rules"])

    assert [rule.id for rule in rules] == ["one", "two"]
    assert {rule.shape for rule in rules} == {RuleShape.CALL}
