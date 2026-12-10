# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Shared base test case for the template tag tests, and the language selector tests."""

from django.contrib.auth.models import User
from django.template import Context, Template
from django.test import TestCase
from django.utils.safestring import SafeText
from django.utils.translation import activate


class TemplateTagsTestCase(TestCase):
    """Base test case for template tags: renders template strings in English."""

    def setUp(self) -> None:
        """Create a test user and activate English."""
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="testpass123")  # noqa: S106
        activate("en")

    def render_template(self, template_string: str, context: dict | None = None) -> SafeText:
        """Render a template string.

        Args:
            template_string: Template source, including the load tag.
            context: The template context.

        Returns:
            The rendered HTML.

        """
        template = Template(template_string)
        return template.render(Context(context or {}))


class LanguageSelectorTemplateTagTest(TemplateTagsTestCase):
    """Tests for the language selector template."""

    def test_language_selector_basic(self) -> None:
        """Render the language selector with the German option."""
        template_string = """
        {% include "insight_ui/components/toggle_language.html" %}
        """
        rendered = self.render_template(template_string)
        assert "de" in rendered
