# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the range_slider component."""

# ruff: noqa: E501

import insight_ui.templatetags.insight_tags
import pytest
from bs4 import BeautifulSoup
from insight_ui.configs.input import SliderConfig

from tests.insight_ui.unit.components.test_template_tags import TemplateTagsTestCase
from tests.soup import found


class TestRangeSlider(TemplateTagsTestCase):
    """Test suite for the range_slider component."""

    def test_slider_config(self) -> None:
        """Test the {% slider %} tag with config dataclass."""
        config = SliderConfig(
            name="range-slider-skip",
            tag_id="range_slider_skip",
            label="Legend Mode: Skip",
            value=6,
            minimum=1,
            maximum=12,
            items=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
            legend_mode="skip",
        )

        result = insight_ui.templatetags.insight_tags.slider(config=config)
        assert result["slider_config"] == config

    def test_slider(self) -> None:
        """Test the {% slider %} tag."""
        template_string = """
        {% load insight_tags %}
        {% slider tag_id="cpu-cores" name="cpu_core_count" value=4 minimum=2 maximum=8 step_size=2 disabled=False label="Choose amount of CPU-Cores:" %}
        """
        rendered = self.render_template(template_string)
        soup = BeautifulSoup(rendered, "html.parser")

        wrapper = found(soup.find("div"))

        label = found(wrapper.find("label"))
        assert "Choose amount of CPU-Cores:" in label.get_text()
        assert label["for"] == "cpu-cores"

        input_element = found(wrapper.find("input"))
        assert input_element["id"] == "cpu-cores"
        assert input_element["name"] == "cpu_core_count"
        assert input_element["value"] == "4"
        assert input_element["min"] == "2"
        assert input_element["max"] == "8"
        assert input_element["step"] == "2"
        assert not input_element.has_attr("disabled")

    def test_slider_config_rejects_value_min_greater_than_value_max(self) -> None:
        """SliderConfig raises ValueError when value_min exceeds value_max in dual mode."""
        with pytest.raises(ValueError, match="value_min"):
            SliderConfig(name="price", dual=True, minimum=0, maximum=1000, value_min=800, value_max=200)

    def test_slider_config_accepts_valid_dual_range(self) -> None:
        """SliderConfig allows a valid value_min/value_max pair in dual mode."""
        config = SliderConfig(name="price", dual=True, minimum=0, maximum=1000, value_min=200, value_max=800)
        assert (config.value_min, config.value_max) == (200, 800)

    def test_slider_uses_a_24_pixel_interaction_target(self) -> None:
        """Range controls keep a minimum WCAG 2.2 target size."""
        config = SliderConfig(name="price", label="Price", dual=True, minimum=0, maximum=1000)

        rendered = self.render_template("{% load insight_tags %}{% slider config %}", {"config": config})
        soup = BeautifulSoup(rendered, "html.parser")

        container = found(soup.select_one("div.slider-dual-container"))
        inputs = soup.find_all("input", {"type": "range"})
        assert "h-6" in container.get_attribute_list("class")
        assert inputs
        assert all("h-full" in input_["class"] for input_ in inputs)

    def test_legend_items_carry_the_share_of_their_value(self) -> None:
        """Each item is placed at the thumb position of its value: 0 at the start, 1 at the end."""
        config = SliderConfig(name="size", minimum=0, maximum=4, items=["XS", "S", "M", "L", "XL"])

        rendered = self.render_template("{% load insight_tags %}{% slider config %}", {"config": config})
        items = BeautifulSoup(rendered, "html.parser").select(".slider-legend-item")

        assert [item.get_text(strip=True) for item in items] == ["XS", "S", "M", "L", "XL"]
        assert [item["style"] for item in items] == [
            f"--insight-legend-position: {share}" for share in ("0.0000", "0.2500", "0.5000", "0.7500", "1.0000")
        ]

    def test_legend_is_hidden_from_screen_readers(self) -> None:
        """The legend repeats the values visually; the slider announces its value itself."""
        config = SliderConfig(name="size", items=["Low", "High"])

        rendered = self.render_template("{% load insight_tags %}{% slider config %}", {"config": config})

        assert found(BeautifulSoup(rendered, "html.parser").select_one(".slider-legend"))["aria-hidden"] == "true"
