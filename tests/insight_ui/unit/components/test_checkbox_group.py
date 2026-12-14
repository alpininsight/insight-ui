# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the checkbox_group component."""

import pytest
from bs4 import BeautifulSoup
from insight_ui.configs.input import CheckboxGroupConfig, CheckboxItemConfig

from tests.insight_ui.unit.components.test_template_tags import TemplateTagsTestCase
from tests.soup import found


class TestCheckboxGroup(TemplateTagsTestCase):
    """Test suite for the checkbox_group component."""

    def test_checkbox_group(self) -> None:
        """Test the {% checkbox_group %} tag."""
        checkbox_context = CheckboxGroupConfig(
            name="language",
            label="Choose languages: (max. 3)",
            items=[
                CheckboxItemConfig(tag_id="english", label="English", value="english"),
                CheckboxItemConfig(tag_id="german", label="German", value="german", checked=True),
                CheckboxItemConfig(tag_id="french", label="French", value="french"),
                CheckboxItemConfig(tag_id="spanish", label="Spanish", value="spanish"),
                CheckboxItemConfig(
                    tag_id="italian", label="Italian (currently not available)", value="italian", disabled=True
                ),
            ],
            as_row=True,
            minimum_checked=1,
            maximum_checked=3,
        )

        template_string = """
        {% load insight_tags %}
        {% checkbox_group checkbox_config %}
        """

        rendered = self.render_template(template_string, {"checkbox_config": checkbox_context})
        soup = BeautifulSoup(rendered, "html.parser")

        wrapper = found(soup.find("fieldset", {"data-insight-checkbox-group": True}))
        assert wrapper["data-minimum-checked"] == "1"

        # Check label (legend element for accessibility)
        legend = found(wrapper.find("legend"))
        assert legend.text == "Choose languages: (max. 3)"

        # Check count of checkboxes
        inputs = wrapper.find_all("input", type="checkbox")
        assert len(inputs) == 5  # noqa: PLR2004

        # Check labels are rendered
        labels = wrapper.find_all("label")
        assert len(labels) == 5  # noqa: PLR2004

        # First checkbox
        assert inputs[0]["id"] == "english"
        assert inputs[0]["name"] == "language"
        assert inputs[0]["value"] == "english"
        assert not inputs[0].has_attr("checked")
        assert not inputs[0].has_attr("disabled")
        assert "English" in labels[0].get_text()

        # Second checkbox (checked)
        assert inputs[1]["id"] == "german"
        assert inputs[1]["name"] == "language"
        assert inputs[1]["value"] == "german"
        assert inputs[1].has_attr("checked")
        assert not inputs[1].has_attr("disabled")
        assert "German" in labels[1].get_text()

        # Fifth checkbox (disabled)
        assert inputs[4]["id"] == "italian"
        assert inputs[4]["name"] == "language"
        assert inputs[4]["value"] == "italian"
        assert not inputs[4].has_attr("checked")
        assert inputs[4].has_attr("disabled")
        assert "Italian" in labels[4].get_text()

    def test_checkbox_group_config_rejects_minimum_greater_than_maximum(self) -> None:
        """CheckboxGroupConfig raises ValueError when minimum_checked exceeds maximum_checked."""
        with pytest.raises(ValueError, match="minimum_checked"):
            CheckboxGroupConfig(name="languages", minimum_checked=3, maximum_checked=1)

    def test_checkbox_group_config_accepts_equal_minimum_and_maximum(self) -> None:
        """CheckboxGroupConfig allows minimum_checked equal to maximum_checked."""
        config = CheckboxGroupConfig(name="languages", minimum_checked=2, maximum_checked=2)
        assert config.minimum_checked == config.maximum_checked == 2  # noqa: PLR2004

    def test_checkbox_item_config_warns_on_disabled_without_reason(self) -> None:
        """CheckboxItemConfig warns when disabled without a disabled_reason."""
        with pytest.warns(UserWarning, match="disabled without a disabled_reason"):
            CheckboxItemConfig(tag_id="en", value="english", label="English", disabled=True)
