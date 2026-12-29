# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the flip_card component."""

from django.utils.safestring import mark_safe
from insight_ui.configs import ImageConfig

from tests.insight_ui.unit.components.test_template_tags import TemplateTagsTestCase


class TestFlipCard(TemplateTagsTestCase):
    """Test suite for the flip_card component."""

    def test_flip_card_back_content_and_style(self) -> None:
        """Flip card can render formatted content on a styled back side."""
        card = {
            "title": "Formatted Flip",
            "content": mark_safe("Front <strong>content</strong>."),
            "image": ImageConfig(url="/static/product.png", alt="Product preview"),
            "back_content": mark_safe("<p>Lorem ipsum</p>"),
        }
        template_string = """
        {% load insight_tags %}
        {% flip_card title=card.title content=card.content image=card.image back_content=card.back_content %}
        """

        rendered = self.render_template(template_string, context={"card": card})
        assert "Front <strong>content</strong>." in rendered
        assert "<p>Lorem ipsum</p>" in rendered
        assert 'data-flip-back aria-hidden="true" inert' in rendered
