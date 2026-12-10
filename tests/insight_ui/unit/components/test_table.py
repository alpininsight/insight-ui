# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the table component."""

from bs4 import BeautifulSoup
from django.utils.safestring import mark_safe
from insight_ui.configs.list import TableConfig

from tests.insight_ui.unit.components.test_template_tags import TemplateTagsTestCase
from tests.soup import found

EDIT_BUTTON = mark_safe('<button class="btn btn-primary">Edit</button>')


class TestTable(TemplateTagsTestCase):
    """Test suite for the table component."""

    def test_table_basic(self) -> None:
        """Render caption, headers and rows of a table config."""
        config = TableConfig(
            headers=["Name", "E-Mail", "Status", "Actions"],
            rows=[
                ["Max Mustermann", "max@example.com", "Active", EDIT_BUTTON],
                ["Anna Schmidt", "anna@example.com", "Inactive", EDIT_BUTTON],
                ["Tom Weber", "tom@example.com", "Active", EDIT_BUTTON],
            ],
            caption="Example of a table component.",
        )

        template_string = """
        {% load insight_tags %}
        {% table config=user_data %}
        """
        rendered = self.render_template(template_string, context={"user_data": config})
        soup = BeautifulSoup(rendered, "html.parser")

        table = found(soup.find("table"))
        assert table.find("caption") is not None

        header_row = found(found(table.find("thead")).find("tr"))
        headers = [th.get_text(strip=True) for th in header_row.find_all("th")]
        assert headers == ["Name", "E-Mail", "Status", "Actions"]

        rows = found(table.find("tbody")).find_all("tr")
        assert len(rows) == 3  # noqa: PLR2004

        first_row = [td.get_text(strip=True) for td in rows[0].find_all("td")]
        assert first_row == ["Max Mustermann", "max@example.com", "Active", "Edit"]

    def test_empty_text_is_shown_without_rows(self) -> None:
        """A table without rows shows empty_text in the body."""
        rendered = self.render_template(
            "{% load insight_tags %}{% table config=c %}",
            {"c": TableConfig(headers=["Name"], rows=[], empty_text="No users found.")},
        )

        assert found(BeautifulSoup(rendered, "html.parser").find("tbody")).get_text(strip=True) == "No users found."
