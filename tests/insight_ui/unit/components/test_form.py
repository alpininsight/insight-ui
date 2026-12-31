# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the form component."""

import re
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from bs4 import BeautifulSoup
from django.template import Context, Template
from insight_ui.configs import (
    ButtonConfig,
    CheckboxConfig,
    CheckboxGroupConfig,
    CheckboxItemConfig,
    FormConfig,
    FormField,
    HtmlInputType,
    HtmxConfig,
    InputFieldConfig,
    MultiselectConfig,
    RadioBlockConfig,
    RadioGroupConfig,
    RadioItemConfig,
    SelectConfig,
    SliderConfig,
    TextareaConfig,
    ToggleConfig,
)

import insight_ui
from tests.inputs import undeclared
from tests.insight_ui.unit.components.test_template_tags import TemplateTagsTestCase
from tests.soup import found

INPUT_CSS = Path("insight_ui/utils/input.css")
BUILT_CSS = Path(insight_ui.__file__).parent / "static/insight_ui/css/tailwind.css"

# The idle rule must be the standalone ".htmx-indicator" selector, never the
# ".htmx-request .htmx-indicator" pair, which is followed by a comma.
IDLE_INDICATOR_HIDDEN = re.compile(r"(?<![\w.-])\.htmx-indicator\s*\{[^}]*\bvisibility:\s*hidden\b")
ACTIVE_INDICATOR_VISIBLE = re.compile(r"\.htmx-request\.htmx-indicator\s*\{[^}]*\bvisibility:\s*visible\b")
IDLE_INDICATOR_FADE = re.compile(r"(?<![\w.-])\.htmx-indicator\s*\{[^}]*\btransition:[^}]*\bopacity\b")


class TestForm(TemplateTagsTestCase):
    """Test suite for the form component."""

    def test_form_basic(self) -> None:
        """Render a form with its title."""
        template_string = """
        {% load insight_tags %}
        {% form title="Test Form" request_url="/api/form_submit/" %}
        """
        rendered = self.render_template(template_string)
        assert "Test Form" in rendered

    def test_htmx_indicator_is_not_itself_the_live_region(self) -> None:
        """The live region must stay in the accessibility tree while the indicator is hidden."""
        rendered = self.render_template(
            "{% load insight_tags %}{% form title='Contact' htmx=htmx %}",
            {"htmx": HtmxConfig(request_url="/submit/", target="#result")},
        )
        soup = BeautifulSoup(rendered, "html.parser")
        indicator = soup.select_one(".htmx-indicator")
        live_region = soup.select_one("[role='status'][aria-live='polite']")

        assert indicator is not None
        assert live_region is not None
        # visibility: hidden drops the indicator from the accessibility tree, so
        # carrying role/aria-live itself would remove the region along with it.
        assert not indicator.has_attr("role")
        assert not indicator.has_attr("aria-live")
        assert "htmx-indicator" not in live_region.get_attribute_list("class")
        assert live_region.select_one(".htmx-indicator") is indicator

    def test_form_config_warns_on_conflicting_request_url_and_htmx(self) -> None:
        """FormConfig warns when both request_url and htmx.request_url are set."""
        with pytest.warns(UserWarning, match="both 'request_url' and 'htmx.request_url'"):
            FormConfig(request_url="/submit/", htmx=HtmxConfig(request_url="/submit-htmx/"))

    def test_form_config_no_warning_with_only_request_url(self) -> None:
        """FormConfig does not warn when only request_url is set."""
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            FormConfig(request_url="/submit/")
        assert len(caught) == 0

    def test_submit_reset_label_and_method_as_tag_arguments(self) -> None:
        """submit_label, reset_label and method work directly on the tag."""
        rendered = self.render_template(
            '{% load insight_tags %}{% form title="Contact" submit_label="Send" reset_label="Clear" '
            'show_reset_button=True method="get" request_url="/search/" %}'
        )
        soup = BeautifulSoup(rendered, "html.parser")
        form = soup.find("form")
        assert form is not None
        assert form["method"] == "get"
        labels = [button.get_text(strip=True) for button in soup.find_all("button")]
        assert "Send" in labels
        assert "Clear" in labels


def render_form(*fields: FormField) -> BeautifulSoup:
    """Render a form with the given fields and parse the result.

    Args:
        *fields: The form fields.

    Returns:
        The parsed form.

    """
    rendered = Template("{% load insight_tags %}{% form config=config %}").render(
        Context({"config": FormConfig(tag_id="test-form", fields=list(fields))})
    )
    return BeautifulSoup(rendered, "html.parser")


@pytest.mark.parametrize(
    ("form_field", "selector"),
    [
        pytest.param(InputFieldConfig(name="email", input_type="email"), "input[type=email][name=email]", id="input"),
        pytest.param(TextareaConfig(name="message"), "textarea[name=message]", id="textarea"),
        pytest.param(SelectConfig(name="topic", options=["Support", "Sales"]), "select[name=topic]", id="select"),
        pytest.param(
            MultiselectConfig(name="tags", options=["Django", "HTMX"]),
            "[data-insight-multiselect][data-name=tags]",
            id="multiselect",
        ),
        pytest.param(CheckboxConfig(name="terms", value="accepted"), "input[type=checkbox][name=terms]", id="checkbox"),
        pytest.param(
            CheckboxGroupConfig(
                name="contact_via", items=[CheckboxItemConfig(tag_id="via-email", value="email", label="E-Mail")]
            ),
            "[data-insight-checkbox-group] input[type=checkbox][name=contact_via]",
            id="checkbox-group",
        ),
        pytest.param(
            RadioGroupConfig(name="size", items=[RadioItemConfig(tag_id="size-s", value="s", label="S")]),
            "input[type=radio][name=size]",
            id="radio-group",
        ),
        pytest.param(
            RadioBlockConfig(name="view", items=[RadioItemConfig(tag_id="table", value="table", label="Table")]),
            "input[type=radio][name=view]",
            id="radio-block",
        ),
        pytest.param(SliderConfig(name="budget", value=40), "input[type=range][name=budget]", id="slider"),
        pytest.param(ToggleConfig(name="newsletter", value="yes"), "input[name=newsletter]", id="toggle"),
    ],
)
def test_form_renders_each_supported_field_inside_one_form(form_field: FormField, selector: str) -> None:
    """Every supported field config renders its control inside the form, without nesting another form.

    Args:
        form_field: The field config.
        selector: Selects the rendered control.

    """
    soup = render_form(form_field)

    forms = soup.find_all("form")
    assert len(forms) == 1
    assert forms[0].select_one(selector) is not None


def test_form_renders_fields_in_given_order() -> None:
    """Fields appear in the order of the config list."""
    soup = render_form(
        SliderConfig(name="budget"),
        InputFieldConfig(name="name"),
        TextareaConfig(name="message"),
    )

    names = [control["name"] for control in soup.select("form [name]") if control["name"] != "csrfmiddlewaretoken"]
    assert names == ["budget", "name", "message"]


@dataclass
class EmailFieldConfig(InputFieldConfig):
    """Project-specific field config derived from a supported one."""

    input_type: HtmlInputType = "email"


def test_form_renders_subclass_of_supported_field_config() -> None:
    """A config derived from a supported field config is accepted and rendered with the parent's template."""
    soup = render_form(EmailFieldConfig(name="email"))

    assert soup.select_one("form input[type=email][name=email]") is not None


def test_form_config_rejects_unsupported_field_config() -> None:
    """Configs that are not form fields are rejected with the list of supported types."""
    with pytest.raises(
        TypeError, match=r"FormConfig\.fields\[0\] must be one of InputFieldConfig, .*, got ButtonConfig\."
    ):
        FormConfig(fields=[undeclared(ButtonConfig(label="Send"))])


def render_htmx_forms(*configs: FormConfig) -> BeautifulSoup:
    """Render several HTMX forms on one page and parse the result.

    Args:
        *configs: The form configs, in page order.

    Returns:
        The parsed page.

    """
    template = "{% load insight_tags %}" + "".join(f"{{% form config=form_{i} %}}" for i in range(len(configs)))
    rendered = Template(template).render(Context({f"form_{i}": config for i, config in enumerate(configs)}))
    return BeautifulSoup(rendered, "html.parser")


def htmx_form(tag_id: str = "", **kwargs: Any) -> FormConfig:  # noqa: ANN401 - passed through to FormConfig
    """Create a form that submits via HTMX.

    Args:
        tag_id: ID of the form.
        **kwargs: Further FormConfig arguments.

    Returns:
        The form config.

    """
    return FormConfig(tag_id=tag_id, htmx=HtmxConfig(request_url="/submit/", target="#result"), **kwargs)


def test_form_loading_indicator_is_scoped_to_its_form() -> None:
    """Each form shows only its own indicator, not every indicator on the page."""
    soup = render_htmx_forms(htmx_form("contact"), htmx_form("newsletter"))

    for form in soup.find_all("form"):
        assert form["hx-indicator"] == "find .htmx-indicator"
        assert form.select_one(".htmx-indicator") is not None


def test_form_loading_indicator_can_be_switched_off() -> None:
    """Without its own indicator the form relies on the global loading bar."""
    form = found(render_htmx_forms(htmx_form("contact", show_loading_indicator=False)).find("form"))

    assert not form.has_attr("hx-indicator")
    assert form.select_one(".htmx-indicator") is None


def test_form_error_containers_are_unique_per_form() -> None:
    """The error container is derived from tag_id, so several forms do not share an ID."""
    soup = render_htmx_forms(htmx_form("contact"), htmx_form("newsletter"))

    assert soup.select_one("#contact-error") is not None
    assert soup.select_one("#newsletter-error") is not None
    assert soup.select_one("#form-error") is None


def test_form_error_container_without_tag_id_keeps_default_id() -> None:
    """A single form without tag_id still offers a known error target."""
    form = found(render_htmx_forms(htmx_form()).find("form"))

    assert form.select_one("#form-error") is not None


def test_form_uses_configured_swap_method() -> None:
    """The swap method of the HtmxConfig is applied instead of always swapping innerHTML."""
    config = FormConfig(
        tag_id="contact", htmx=HtmxConfig(request_url="/submit/", target="#result", swap_method="outerHTML")
    )

    assert found(render_htmx_forms(config).find("form"))["hx-swap"] == "outerHTML"


def test_css_source_hides_idle_htmx_indicator_from_accessibility_tree() -> None:
    """Opacity alone leaves the indicator in the accessibility tree; visibility removes it."""
    css = INPUT_CSS.read_text()

    assert IDLE_INDICATOR_HIDDEN.search(css), "Idle .htmx-indicator must set visibility: hidden"
    assert ACTIVE_INDICATOR_VISIBLE.search(css), ".htmx-request must restore visibility: visible"
    assert IDLE_INDICATOR_FADE.search(css), "The opacity fade must survive the visibility fix"


def test_built_css_hides_idle_htmx_indicator_from_accessibility_tree() -> None:
    """The shipped stylesheet must carry the fix, so a missing rebuild fails here."""
    css = BUILT_CSS.read_text()

    assert IDLE_INDICATOR_HIDDEN.search(css), "Rebuild tailwind.css: idle indicator is still only faded out"
    assert ACTIVE_INDICATOR_VISIBLE.search(css), "Rebuild tailwind.css: .htmx-request never restores visibility"
