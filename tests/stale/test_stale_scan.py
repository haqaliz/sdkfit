"""The stale scan: Python and TS reuse the locators, Swift uses its own scanner."""

from sdkfit.stale.rule import Ecosystem, RuleShape, StaleRule, bundled_rules
from sdkfit.stale.scan import StaleReport, scan_stale


def a_repo(tmp_path, files):
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def a_report(report):
    return {
        finding.rule.id: [site.line for site in finding.sites]
        for finding in report.findings
    }


def test_python_rules_flag_fastapi_and_pydantic_idioms(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "app/main.py": "from fastapi import FastAPI\n"
            "from pydantic import BaseModel, validator\n"
            "\n"
            "app = FastAPI()\n"
            "\n"
            "@app.on_event(\"startup\")\n"
            "async def startup():\n"
            "    pass\n"
            "\n"
            "class User(BaseModel):\n"
            "    name: str\n"
            "\n"
            "    @validator(\"name\")\n"
            "    def check(cls, value):\n"
            "        return value\n",
            "app/settings.py": "from pydantic import BaseSettings\n"
            "\n"
            "class Settings(BaseSettings):\n"
            "    pass\n",
        },
    )

    report = scan_stale(repo, bundled_rules())

    assert a_report(report) == {
        "fastapi-on-event": [6],
        "pydantic-base-settings": [1],
        "pydantic-validator": [13],
    }
    assert all(
        site.path for finding in report.findings for site in finding.sites
    )


def test_a_python_file_without_the_import_reports_nothing(tmp_path):
    repo = a_repo(
        tmp_path,
        {"app/main.py": "app.on_event(\"startup\")\n"},
    )

    report = scan_stale(repo, bundled_rules())

    assert report.findings == ()


def test_vue_rules_flag_the_removed_global_api(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "src/main.ts": "import Vue from \"vue\";\n"
            "Vue.filter(\"currency\", (value: number) => String(value));\n"
            "Vue.prototype.$http = fetch;\n"
            "new Vue({ el: \"#app\" });\n",
        },
    )

    report = scan_stale(repo, bundled_rules())

    assert a_report(report) == {
        "vue2-filter": [2],
        "vue2-new-vue": [4],
        "vue2-prototype": [3],
    }


def test_a_plain_vue_call_is_not_the_new_constructor(tmp_path):
    repo = a_repo(
        tmp_path,
        {"src/main.ts": "import Vue from \"vue\";\nVue({ el: \"#app\" });\n"},
    )

    report = scan_stale(repo, bundled_rules())

    assert report.findings == ()


def test_swift_rules_flag_swiftui_deprecations(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "Sources/App.swift": "import SwiftUI\n"
            "\n"
            "struct Root: View {\n"
            "    @State private var name = \"\"\n"
            "    var body: some View {\n"
            "        NavigationView {\n"
            "            Text(name)\n"
            "                .foregroundColor(.red)\n"
            "                .onChange(of: name, perform: { _ in })\n"
            "        }\n"
            "    }\n"
            "}\n",
        },
    )

    report = scan_stale(repo, bundled_rules())

    assert a_report(report) == {
        "swiftui-foreground-color": [8],
        "swiftui-navigation-view": [6],
        "swiftui-onchange-perform": [9],
    }


def test_a_custom_rule_is_scanned(tmp_path):
    rule = StaleRule(
        id="pydantic-root-validator-custom",
        ecosystem=Ecosystem.PYTHON,
        module="pydantic",
        symbol="root_validator",
        chain="root_validator",
        shape=RuleShape.CALL,
        title="root_validator is deprecated",
        replacement="Use model_validator.",
    )
    repo = a_repo(
        tmp_path,
        {
            "app/models.py": "from pydantic import root_validator\n"
            "\n"
            "@root_validator(pre=True)\n"
            "def check(cls, values):\n"
            "    return values\n",
        },
    )

    report = scan_stale(repo, [rule])

    assert a_report(report) == {"pydantic-root-validator-custom": [3]}


def test_an_empty_repository_is_a_clean_report(tmp_path):
    report = scan_stale(tmp_path, bundled_rules())

    assert report.findings == ()
    assert report.rules_checked == len(bundled_rules())


def test_the_report_is_canonical_and_json_ready(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "src/main.ts": "import Vue from \"vue\";\nVue.filter(\"x\", String);\n",
        },
    )

    first = scan_stale(repo, bundled_rules()).to_json()
    second = scan_stale(repo, bundled_rules()).to_json()

    assert first == second
    assert isinstance(scan_stale(repo, bundled_rules()), StaleReport)
    assert '"command":"stale"' in first
