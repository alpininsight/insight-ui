# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for button colors, variants and states and the matching badge options."""

import pytest
from bs4 import BeautifulSoup
from django.template import Context, Template
from insight_ui.configs import BUTTON_COLOR_VALUES, BadgeConfig, ColorType, HtmxConfig

from tests.soup import found


def render(template: str, context: dict | None = None) -> BeautifulSoup:
    """Render a template snippet with insight_tags loaded.

    Args:
        template: Template source without the load tag.
        context: Template context; empty if None.

    Returns:
        The parsed HTML.

    """
    html = Template("{% load insight_tags %}" + template).render(Context(context or {}))
    return BeautifulSoup(html, "html.parser")


def button_classes(arguments: str) -> list[str]:
    """Render a button and return the classes of the button or link element.

    Args:
        arguments: Button tag arguments besides the label.

    Returns:
        The classes of the element.

    """
    soup = render(f'{{% button label="Save" {arguments} %}}')
    return found(soup.find("button") or soup.find("a")).get_attribute_list("class")


@pytest.mark.parametrize("color", BUTTON_COLOR_VALUES)
@pytest.mark.parametrize("variant", ["outline", "subtle"])
def test_colored_variants_combine_a_variant_and_a_color_class(color: str, variant: str) -> None:
    """The variant class builds the look from the color class.

    Args:
        color: The button color.
        variant: The colored variant.

    """
    classes = button_classes(f'color="{color}" variant="{variant}"')

    assert {"btn", f"btn-{variant}", f"btn-{color}"} <= set(classes)


@pytest.mark.parametrize("color", BUTTON_COLOR_VALUES)
def test_solid_needs_no_variant_class(color: str) -> None:
    """Solid is the default look of .btn, so only the color class is rendered.

    Args:
        color: The button color.

    """
    classes = button_classes(f'color="{color}" variant="solid"')

    assert {"btn", f"btn-{color}"} <= set(classes)
    assert not [c for c in classes if c in {"btn-solid", "btn-outline", "btn-subtle", "btn-link", "btn-plain"}]


def test_solid_primary_is_the_default() -> None:
    """Without color and variant a button is a filled primary button."""
    classes = button_classes("")

    assert "btn-primary" in classes
    assert "btn-solid" not in classes


@pytest.mark.parametrize("variant", ["link", "plain"])
def test_link_and_plain_ignore_the_color(variant: str) -> None:
    """Link and plain use the link or text color, so no color class is rendered.

    Args:
        variant: The variant that ignores the color.

    """
    classes = button_classes(f'color="danger" variant="{variant}"')

    assert f"btn-{variant}" in classes
    assert not [c for c in classes if c in {f"btn-{color}" for color in BUTTON_COLOR_VALUES}]


def test_disabled_button_keeps_its_color_and_uses_the_attribute() -> None:
    """The disabled look comes from aria-disabled, so a script can enable the button again by removing it."""
    soup = render('{% button label="Delete" color="danger" disabled=True disabled_reason="" %}')
    button = found(soup.find("button"))

    assert button["aria-disabled"] == "true"
    assert "btn-danger" in button["class"]
    assert "btn-disabled" not in button["class"]


def test_disabled_button_stays_focusable_without_actions() -> None:
    """A disabled button is not disabled natively, so it keeps the focus and its reason; it has no actions."""
    soup = render(
        '{% button label="Save" button_type="submit" on_click="save()" hx_post="/save/" '
        'disabled=True disabled_reason="Nothing changed" %}'
    )
    button = found(soup.find("button"))

    assert not button.has_attr("disabled")
    assert not button.has_attr("onclick")
    assert not button.has_attr("hx-post")
    assert button["type"] == "submit"
    assert button["data-insight-tooltip"] == "Nothing changed"


def test_disabled_link_is_aria_disabled_without_href_or_requests() -> None:
    """Browsers do not block clicks on links, so a disabled link drops href and hx attributes."""
    soup = render('{% button label="Docs" request_url="/docs/" hx_get="/docs/" disabled=True disabled_reason="" %}')
    link = found(soup.find("a"))

    assert link["aria-disabled"] == "true"
    assert not link.has_attr("href")
    assert not link.has_attr("hx-get")


def test_aria_and_hx_arguments_keep_their_prefix() -> None:
    """aria_* and hx_* arguments render as aria-* and hx-* attributes."""
    button = found(render('{% button label="Menu" aria_expanded="false" hx_get="/menu/" %}').find("button"))

    assert button["aria-expanded"] == "false"
    assert button["hx-get"] == "/menu/"


def test_data_attributes_reject_other_prefixes() -> None:
    """Only data, aria and hx attributes can be rendered from DataAttrConfig lists."""
    with pytest.raises(ValueError, match="Invalid attribute prefix 'on'"):
        render('{% data_attributes attrs prefix="on" %}', {"attrs": []})


def test_alert_close_button_uses_the_plain_variant() -> None:
    """The close icon takes the text color, so it stays visible on every alert color."""
    button = found(
        render('{% alert message="Saved" severity="success" %}').find("button", attrs={"aria-label": "Close"})
    )

    assert "btn-plain" in button["class"]


# --- Badges ------------------------------------------------------------------


def test_badge_renders_its_color_class() -> None:
    """The badge color is a class of its own."""
    badge = found(render('{% badge label="New" color="success" %}').find(class_="badge"))

    assert "badge-success" in badge["class"]
    assert "badge-disabled" not in badge["class"]


def test_disabled_badge_is_dimmed_and_disables_its_remove_button() -> None:
    """A disabled badge cannot be removed."""
    config = BadgeConfig(label="Draft", disabled=True, remove_htmx=HtmxConfig(request_url="/filters/", target="#list"))
    soup = render("{% badge config=config %}", {"config": config})

    assert "badge-disabled" in found(soup.find(class_="badge"))["class"]
    assert found(soup.find("button"))["aria-disabled"] == "true"


@pytest.mark.parametrize(("color", "button_class"), [("neutral", "btn-plain"), ("danger", "btn-danger")])
def test_remove_button_follows_the_badge_color(color: ColorType, button_class: str) -> None:
    """The remove icon matches the badge; neutral has no button color and uses the text color.

    Args:
        color: The badge color.
        button_class: The expected class of the remove button.

    """
    config = BadgeConfig(label="Tag", color=color, remove_htmx=HtmxConfig(request_url="/filters/", target="#list"))
    button = found(render("{% badge config=config %}", {"config": config}).find("button"))

    assert button_class in button["class"]
