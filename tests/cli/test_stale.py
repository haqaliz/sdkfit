"""``sdkfit stale``: a ruleset scan with honest exit codes and stable JSON."""

import json

from sdkfit.cli import main


def a_repo(tmp_path, files):
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def a_vue_repo(tmp_path):
    return a_repo(
        tmp_path,
        {
            "src/main.ts": "import Vue from \"vue\";\n"
            "Vue.filter(\"currency\", (value: number) => String(value));\n",
        },
    )


def test_stale_clean_repo_returns_zero(tmp_path, capsys):
    repo = a_repo(tmp_path, {"main.py": "print('clean')\n"})

    code = main(["stale", str(repo)])

    out = capsys.readouterr().out
    assert code == 0
    assert "0 findings" in out


def test_stale_findings_return_one_and_show_the_rule(tmp_path, capsys):
    code = main(["stale", str(a_vue_repo(tmp_path))])

    out = capsys.readouterr().out
    assert code == 1
    assert "vue2-filter" in out
    assert "src/main.ts:2:5" in out
    assert "Use a computed property" in out


def test_stale_json_is_one_stable_envelope(tmp_path, capsys):
    repo = a_vue_repo(tmp_path)

    code = main(["stale", str(repo), "--json"])

    first = capsys.readouterr().out
    code_again = main(["stale", str(repo), "--json"])
    second = capsys.readouterr().out
    assert code == code_again == 1
    assert first == second
    envelope = json.loads(first)
    assert envelope["command"] == "stale"
    assert envelope["summary"]["ambiguous"] == 0
    assert envelope["summary"]["findings"] == 1
    assert envelope["summary"]["sites"] == 1
    assert envelope["summary"]["rules"] == envelope["rules"]
    finding = envelope["findings"][0]
    assert finding["rule"]["id"] == "vue2-filter"
    assert finding["sites"][0]["path"] == "src/main.ts"
    assert finding["sites"][0]["line"] == 2


def test_stale_custom_rules_append(tmp_path, capsys):
    repo = a_repo(
        tmp_path,
        {
            "models.py": "from pydantic import root_validator\n"
            "@root_validator(pre=True)\n"
            "def check(cls, values):\n"
            "    return values\n",
        },
    )
    custom = tmp_path / "custom.yaml"
    custom.write_text(
        "ecosystem: python\n"
        "rules:\n"
        "  - id: team-root-validator\n"
        "    module: pydantic\n"
        "    symbol: root_validator\n"
        "    shape: call\n"
        "    title: team rule\n"
        "    replacement: use model_validator\n",
        encoding="utf-8",
    )

    code = main(["stale", str(repo), "--rules", str(custom)])

    out = capsys.readouterr().out
    assert code == 1
    assert "team-root-validator" in out


def test_a_bad_ruleset_is_an_exit_two_and_no_traceback(tmp_path, capsys):
    repo = a_repo(tmp_path, {"main.py": "print('clean')\n"})
    bad = tmp_path / "bad.yaml"
    bad.write_text("ecosystem: cobol\nrules: []\n", encoding="utf-8")

    code = main(["stale", str(repo), "--rules", str(bad)])

    err = capsys.readouterr().err
    assert code == 2
    assert "unknown ecosystem 'cobol'" in err
    assert "Traceback" not in err


def test_a_duplicate_custom_id_is_an_exit_two(tmp_path, capsys):
    repo = a_repo(tmp_path, {"main.py": "print('clean')\n"})
    custom = tmp_path / "custom.yaml"
    custom.write_text(
        "ecosystem: vue\n"
        "rules:\n"
        "  - id: vue2-filter\n"
        "    module: vue\n"
        "    symbol: filter\n"
        "    chain: Vue.filter\n"
        "    shape: call\n"
        "    title: duplicate\n"
        "    replacement: duplicate\n",
        encoding="utf-8",
    )

    code = main(["stale", str(repo), "--rules", str(custom)])

    err = capsys.readouterr().err
    assert code == 2
    assert "duplicate rule id 'vue2-filter'" in err


def test_stale_help_is_zero(capsys):
    code = main(["stale", "--help"])

    assert code == 0
    assert "stale" in capsys.readouterr().out
