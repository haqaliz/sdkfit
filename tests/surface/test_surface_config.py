"""The config surface: dotted keys added, removed or changed; bad syntax is named."""

import pytest

from sdkfit.surface.config import ConfigError, diff_config


def test_dependency_additions_and_removals_are_reported():
    old = '[project]\nname = "shop"\ndependencies = ["requests>=2"]\n'
    new = '[project]\nname = "shop"\ndependencies = ["requests>=2", "httpx>=0.27"]\n'

    changes = diff_config("pyproject.toml", old, new)

    (change,) = changes
    assert change.key == "project.dependencies"
    assert change.before == ["requests>=2"]
    assert change.after == ["requests>=2", "httpx>=0.27"]


def test_package_json_scalars_and_maps_are_flattened():
    old = '{"name": "shop", "dependencies": {"left-pad": "^1"}}'
    new = '{"name": "shop", "dependencies": {"lodash": "^4"}}'

    changes = diff_config("package.json", old, new)

    by_key = {change.key: change for change in changes}
    assert by_key["dependencies.left-pad"].before == "^1"
    assert by_key["dependencies.left-pad"].after is None
    assert by_key["dependencies.lodash"].before is None
    assert by_key["dependencies.lodash"].after == "^4"


def test_an_unchanged_config_has_no_changes():
    text = '[project]\nname = "shop"\n'

    assert diff_config("pyproject.toml", text, text) == []


@pytest.mark.parametrize(
    "path", ["pyproject.toml", "package.json", "sdkfit.toml"]
)
def test_bad_syntax_is_a_named_error(path):
    with pytest.raises(ConfigError, match=path):
        diff_config(path, "not valid {", "")
