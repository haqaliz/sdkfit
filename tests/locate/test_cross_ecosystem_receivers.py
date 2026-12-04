"""Receiver inference across Rust crates and C# namespaces (T20b)."""

from sdkfit.detect import Change, ChangeKind, Location
from sdkfit.locate import (
    CSharpLocateConfig,
    RustLocateConfig,
    SiteShape,
    locate_csharp,
    locate_rust,
)

ROOT = "stripe"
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


def test_a_rust_crate_helper_roots_the_receiver(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "Cargo.toml": '[workspace]\nmembers = ["lib", "app"]\n',
            "lib/Cargo.toml": '[package]\nname = "shop-lib"\n',
            "lib/src/lib.rs": "use stripe::Client;\n"
            "\n"
            "pub fn make_client() -> Client {\n"
            "    Client::new(\"key\")\n"
            "}\n",
            "app/Cargo.toml": '[package]\nname = "shop-app"\n',
            "app/src/main.rs": "use shop_lib::make_client;\n"
            "\n"
            "fn main() {\n"
            "    let client = make_client();\n"
            "    client.charges().create(params);\n"
            "}\n",
        },
    )
    config = RustLocateConfig(
        sdk_package=ROOT,
        operations={"POST /v1/charges": "Client.charges.create"},
    )

    result = locate_rust(a_removed_endpoint(), repo, config)

    assert [
        (site.path, site.line, site.shape, site.symbol) for site in result.certain
    ] == [("app/src/main.rs", 5, SiteShape.CALL, "create")]
    assert result.ambiguous == ()
    assert result.reason is None


def test_a_duplicated_rust_crate_helper_is_not_evidence(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "Cargo.toml": '[workspace]\nmembers = ["lib", "app"]\n',
            "lib/Cargo.toml": '[package]\nname = "shop-lib"\n',
            "lib/src/lib.rs": "pub mod a;\npub mod b;\n",
            "lib/src/a.rs": "use stripe::Client;\n"
            "pub fn make_client() -> Client { Client::new(\"a\") }\n",
            "lib/src/b.rs": "use stripe::Charges;\n"
            "pub fn make_client() -> Charges { Charges::new() }\n",
            "app/src/main.rs": "use shop_lib::make_client;\n"
            "fn main() {\n"
            "    let client = make_client();\n"
            "    client.amount;\n"
            "}\n",
        },
    )

    result = locate_rust(a_component_rename(), repo, RustLocateConfig(sdk_package=ROOT))

    assert result.certain == ()
    assert result.reason is not None


def test_a_csharp_namespace_factory_roots_the_receiver(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "lib/Factory.cs": "using Stripe;\n"
            "namespace Shop.Lib {\n"
            "  public static class Factory {\n"
            "    public static StripeClient Make() { return new StripeClient(); }\n"
            "  }\n"
            "}\n",
            "app/Program.cs": "using Shop.Lib;\n"
            "class Program {\n"
            "  void Run() {\n"
            "    var client = Factory.Make();\n"
            "    client.Charges.New();\n"
            "  }\n"
            "}\n",
        },
    )
    config = CSharpLocateConfig(
        sdk_package="Stripe",
        operations={"POST /v1/charges": "StripeClient.Charges.New"},
    )

    result = locate_csharp(a_removed_endpoint(), repo, config)

    assert [
        (site.path, site.line, site.shape, site.symbol) for site in result.certain
    ] == [("app/Program.cs", 5, SiteShape.CALL, "New")]
    assert result.ambiguous == ()
    assert result.reason is None


def test_a_duplicated_csharp_namespace_factory_is_not_evidence(tmp_path):
    repo = a_repo(
        tmp_path,
        {
            "one/Factory.cs": "using Stripe;\n"
            "namespace Shop.One {\n"
            "  public static class Factory {\n"
            "    public static StripeClient Make() { return new StripeClient(); }\n"
            "  }\n"
            "}\n",
            "two/Factory.cs": "using Stripe;\n"
            "namespace Shop.Two {\n"
            "  public static class Factory {\n"
            "    public static StripeCharges Make() { return new StripeCharges(); }\n"
            "  }\n"
            "}\n",
            "app/Program.cs": "using Shop.One;\n"
            "class Program {\n"
            "  void Run() {\n"
            "    var client = Factory.Make();\n"
            "    client.amount.Get();\n"
            "  }\n"
            "}\n",
        },
    )

    result = locate_csharp(
        a_component_rename(), repo, CSharpLocateConfig(sdk_package="Stripe")
    )

    assert result.certain == ()
    assert result.reason is not None
