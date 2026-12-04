"""Mock-assertion forms: call_args subscripts and assert_has_calls (T2b)."""

import ast

from sdkfit.detect import Change, ChangeKind, Location
from sdkfit.locate import LocateConfig, SiteShape, locate
from sdkfit.locate.scan import _Source, _Visitor, scan

CHARGE = "#/components/schemas/Charge/properties"


def source(text, path="m.py"):
    return _Source(path, tuple(text.split("\n")))


def visitor_for(text):
    tree = ast.parse(text)
    return tree, _Visitor(
        source(text), "stripe", {"stripe": ("stripe",)}, set()
    )


def a_component_rename():
    return Change(
        kind=ChangeKind.RENAMED,
        location=Location(pointer=CHARGE),
        before="amount",
        after="amount_cents",
        breaking=True,
        confidence="inferred",
    )


def test_call_args_kwargs_subscript_is_a_dict_key():
    tree, visitor = visitor_for(
        'stripe.checkout.Session.create.call_args.kwargs["amount"]\n'
    )

    visitor.visit(tree)

    [hit] = [item for item in visitor.hits if item.symbol == "amount"]
    assert (hit.shape, hit.chain, hit.rooted) == (
        SiteShape.DICT_KEY,
        ("checkout", "Session", "create"),
        True,
    )


def test_call_args_positional_subscript_is_a_dict_key():
    tree, visitor = visitor_for(
        'stripe.checkout.Session.create.call_args[1]["amount"]\n'
    )

    visitor.visit(tree)

    [hit] = [item for item in visitor.hits if item.symbol == "amount"]
    assert (hit.shape, hit.chain, hit.rooted) == (
        SiteShape.DICT_KEY,
        ("checkout", "Session", "create"),
        True,
    )


def test_unrooted_call_args_subscript_is_not_attributed():
    tree, visitor = visitor_for('create.call_args.kwargs["amount"]\n')

    visitor.visit(tree)

    [hit] = [item for item in visitor.hits if item.symbol == "amount"]
    assert (hit.chain, hit.rooted) == ((), False)


def test_assert_has_calls_keywords_use_the_mocked_operation_chain():
    tree, visitor = visitor_for(
        "stripe.checkout.Session.create.assert_has_calls([\n"
        "    call(amount=1),\n"
        "    call(amount=2),\n"
        "])\n"
    )

    visitor.visit(tree)

    hits = [item for item in visitor.hits if item.symbol == "amount"]
    assert [
        (item.line, item.shape, item.chain, item.rooted) for item in hits
    ] == [
        (2, SiteShape.KEYWORD, ("checkout", "Session", "create"), True),
        (3, SiteShape.KEYWORD, ("checkout", "Session", "create"), True),
    ]


def test_a_call_args_site_is_certain_end_to_end(tmp_path):
    (tmp_path / "app.py").write_text(
        "import stripe\n"
        "\n"
        'stripe.checkout.Session.create.call_args.kwargs["amount"]\n',
        encoding="utf-8",
    )

    result = locate(
        a_component_rename(), tmp_path, LocateConfig(sdk_package="stripe")
    )

    assert [
        (site.path, site.line, site.shape, site.symbol) for site in result.certain
    ] == [("app.py", 3, SiteShape.DICT_KEY, "amount")]
    assert result.ambiguous == ()


def test_an_assert_has_calls_site_is_certain_end_to_end(tmp_path):
    (tmp_path / "app.py").write_text(
        "import stripe\n"
        "\n"
        "stripe.checkout.Session.create.assert_has_calls([\n"
        "    call(amount=1),\n"
        "])\n",
        encoding="utf-8",
    )

    result = locate(
        a_component_rename(), tmp_path, LocateConfig(sdk_package="stripe")
    )

    assert [
        (site.path, site.line, site.shape, site.symbol) for site in result.certain
    ] == [("app.py", 4, SiteShape.KEYWORD, "amount")]
    assert result.ambiguous == ()
