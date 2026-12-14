# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests that every config field holding other configs accepts only config instances."""

import dataclasses
import inspect
from typing import TYPE_CHECKING, Any, TypeAliasType, get_args, get_origin, get_type_hints

import pytest
from insight_ui.configs import BadgeConfig, BadgeListConfig, ChartConfig, RadioBlockConfig, ToggleViewConfig

from insight_ui import configs
from tests.inputs import undeclared

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

type ConfigClass = type[DataclassInstance]

# Required fields that hold a single config; the nested check reads them like the field under test.
EXTRA_REQUIRED: dict[type, dict[str, Any]] = {
    ToggleViewConfig: {"view_switch": RadioBlockConfig(name="view")},
}


def holds_configs(annotation: object) -> bool:
    """Tell whether an annotation names a config class, also inside a union, a list or a type alias.

    Args:
        annotation: A resolved field annotation.

    Returns:
        True if a config class appears anywhere in it.

    """
    if isinstance(annotation, TypeAliasType):
        annotation = annotation.__value__
    if inspect.isclass(annotation) and dataclasses.is_dataclass(annotation):
        return True
    return any(holds_configs(argument) for argument in get_args(annotation))


def nested_fields() -> list[Any]:
    """Return a test parameter for every field of a public config class that holds configs.

    Returns:
        One parameter per field: the config class, the field name and whether the field is a list.

    """
    params = []
    config_classes = {
        value for value in vars(configs).values() if inspect.isclass(value) and dataclasses.is_dataclass(value)
    }
    for config_class in sorted(config_classes, key=lambda config_class: config_class.__name__):
        hints = get_type_hints(config_class)
        for field in dataclasses.fields(config_class):
            if holds_configs(hints[field.name]):
                many = get_origin(hints[field.name]) is list
                params.append(pytest.param(config_class, field.name, many, id=f"{config_class.__name__}.{field.name}"))
    return params


def required_placeholders(config_class: ConfigClass, skip: str) -> dict[str, Any]:
    """Fill the required fields: text, an empty list for a list; the nested check runs before anything else.

    Args:
        config_class: The config class to build.
        skip: The field the test sets itself.

    Returns:
        A placeholder for every required field except skip.

    """
    hints = get_type_hints(config_class)
    values: dict[str, Any] = {
        field.name: [] if get_origin(hints[field.name]) is list else "x"
        for field in dataclasses.fields(config_class)
        if field.init and field.default is dataclasses.MISSING and field.default_factory is dataclasses.MISSING
    }
    values.update(EXTRA_REQUIRED.get(config_class, {}))
    values.pop(skip, None)
    return values


@pytest.mark.parametrize(("config_class", "name", "many"), nested_fields())
def test_nested_field_rejects_a_dict(config_class: ConfigClass, name: str, many: bool) -> None:
    """A dict in place of a config is rejected; it would skip the validation of the config it stands for.

    Args:
        config_class: The config class with the nested field.
        name: The field that holds configs.
        many: Whether the field holds a list of configs.

    """
    label = f"{config_class.__name__}\\.{name}" + ("\\[0\\]" if many else "")

    with pytest.raises(TypeError, match=f"^{label} must be .+, got dict\\.$"):
        config_class(**required_placeholders(config_class, name), **{name: [{}] if many else {}})


def test_list_field_rejects_a_single_config() -> None:
    """A field that holds a list of configs names the expected list when it gets a single config."""
    with pytest.raises(TypeError, match=r"^BadgeListConfig\.items must be a list of BadgeConfig, got BadgeConfig\.$"):
        BadgeListConfig(tag_id="tags", label="Tags", items=undeclared(BadgeConfig(label="New")))


def test_required_config_field_rejects_none() -> None:
    """None is only accepted where the field is optional."""
    with pytest.raises(TypeError, match=r"^ChartConfig\.dataset must be ChartDatasetConfig, got NoneType\.$"):
        ChartConfig(tag_id="chart", dataset=undeclared(None))
