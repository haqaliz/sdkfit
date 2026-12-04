"""Repo-wide receiver inference across package boundaries (T20)."""

from sdkfit.detect import Change, ChangeKind, Location
from sdkfit.locate import (
    GoLocateConfig,
    LocateConfig,
    SiteShape,
    TsLocateConfig,
    locate,
    locate_go,
    locate_ts,
)

ROOT = "github.com/stripe/stripe-go/v76"
CHARGE = "#/components/schemas/Charge/properties"


def a_repo(tmp_path, files):
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def a_component_rename(before="amount", after="amount_cents"):
    return Change(
        kind=ChangeKind.RENAMED,
        location=Location(pointer=CHARGE),
        before=before,
        after=after,
        breaking=True,
        confidence="inferred",
    )


def a_removed_endpoint():
    return Change(
        kind=ChangeKind.ENDPOINT_REMOVED,
        location=Location(
            pointer="#/paths/~1v1~1charges", method="post", path="/v1/charges"
        ),
        breaking=True,
    )


def test_a_ts_workspace_helper_roots_the_receiver(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "package.json": '{"name": "app", "workspaces": ["packages/*"]}',
            "packages/lib/package.json": '{"name": "@scope/lib"}',
            "packages/lib/src/client.ts": "import Stripe from \"stripe\";\n"
            "\n"
            "export function makeClient(): Stripe.Client {\n"
            "  return new Stripe.Client(\"key\");\n"
            "}\n",
            "packages/app/package.json": '{"name": "@scope/app"}',
            "packages/app/src/app.ts": "import { makeClient } from \"@scope/lib\";\n"
            "\n"
            "const client = makeClient();\n"
            "client.amount;\n",
        },
    )

    result = locate_ts(a_component_rename(), repo, TsLocateConfig(sdk_package="stripe"))

    assert [
        (site.path, site.line, site.shape, site.symbol) for site in result.certain
    ] == [("packages/app/src/app.ts", 4, SiteShape.ATTRIBUTE, "amount")]
    assert result.ambiguous == ()
    assert result.reason is None


def test_a_duplicated_ts_package_helper_is_not_evidence(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "packages/one/package.json": '{"name": "@scope/one"}',
            "packages/one/src/one.ts": "import Stripe from \"stripe\";\n"
            "export function makeClient(): Stripe.Client { return new Stripe.Client(); }\n",
            "packages/two/package.json": '{"name": "@scope/two"}',
            "packages/two/src/two.ts": "import Stripe from \"stripe\";\n"
            "export function makeClient(): Stripe.Charges { return new Stripe.Charges(); }\n",
            "packages/app/src/app.ts": "import { makeClient } from \"@scope/one\";\n"
            "const client = makeClient();\n"
            "client.amount;\n",
        },
    )

    result = locate_ts(a_component_rename(), repo, TsLocateConfig(sdk_package="stripe"))

    assert result.certain == ()
    assert any(
        group.reason.value == "UNROOTED_RECEIVER" for group in result.ambiguous
    )


def test_a_go_module_helper_roots_the_receiver(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "go.mod": "module example.com/app\n\ngo 1.22\n",
            "lib/client.go": "package lib\n"
            "\n"
            f'import s "{ROOT}"\n'
            "\n"
            "func NewClient() *s.Client {\n"
            "    return nil\n"
            "}\n",
            "app/main.go": "package app\n"
            "\n"
            "import \"example.com/app/lib\"\n"
            "\n"
            "func main() {\n"
            "    client := lib.NewClient()\n"
            "    client.Charges.New(params)\n"
            "}\n",
        },
    )
    config = GoLocateConfig(
        sdk_package=ROOT,
        package_name="stripe",
        operations={"POST /v1/charges": "Client.Charges.New"},
    )

    result = locate_go(a_removed_endpoint(), repo, config)

    assert [
        (site.path, site.line, site.shape, site.symbol) for site in result.certain
    ] == [("app/main.go", 7, SiteShape.CALL, "New")]
    assert result.ambiguous == ()
    assert result.reason is None


def test_a_python_package_helper_roots_the_receiver(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "lib/__init__.py": "",
            "lib/client.py": "import stripe\n"
            "\n"
            "def make_client() -> stripe.Client:\n"
            "    return stripe.Client(\"key\")\n",
            "app/__init__.py": "",
            "app/main.py": "from lib.client import make_client\n"
            "\n"
            "client = make_client()\n"
            "client.charges.create(amount=1)\n",
        },
    )

    result = locate(
        a_component_rename(),
        repo,
        LocateConfig(sdk_package="stripe"),
    )

    assert [(site.path, site.line, site.symbol) for site in result.certain] == [
        ("app/main.py", 4, "amount")
    ]
    assert result.ambiguous == ()
    assert result.reason is None
