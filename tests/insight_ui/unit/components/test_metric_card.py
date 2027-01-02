# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for the public metric card API."""

import pytest
from insight_ui.configs import MetricCardConfig

from tests.insight_ui.unit.components.test_template_tags import TemplateTagsTestCase


class TestMetricCard(TemplateTagsTestCase):
    """Render the public Config and the inline API."""

    def test_linked_metric(self) -> None:
        """One link includes both the measurement label and the caller's display value."""
        metric = MetricCardConfig(label="Open requests", value="24", trend="up", trend_label="+12%", href="/requests/")
        html = self.render_template(
            '{% load insight_tags %}{% metric_card config=metric tag_id="queue" %}', {"metric": metric}
        )
        assert html.count("<a ") == 1
        assert 'id="queue"' in html
        assert 'href="/requests/"' in html
        assert all(text in html for text in ("Open requests", "24", "Increase", "+12%"))

    def test_missing_and_zero(self) -> None:
        """Do not turn a zero count into missing data or add an empty link."""
        html = self.render_template(
            '{% load insight_tags %}{% metric_card label="Waiting" value=0 %}{% metric_card label="Latency" %}'
        )
        assert html.count("Not available") == 1
        assert ">0</strong>" in html
        assert "<a " not in html

    def test_plain_text_and_status(self) -> None:
        """Render status, icon and neutral trend without trusting any label markup."""
        html = self.render_template(
            '{% load insight_tags %}{% metric_card label=text value=text description=text icon="users" '
            'trend="neutral" trend_label=text status=text status_color="success" %}',
            {"text": "<em>untrusted</em>"},
        )
        assert "<em>" not in html
        escaped_fields = 5
        assert html.count("&lt;em&gt;untrusted&lt;/em&gt;") >= escaped_fields
        assert "Unchanged" in html
        assert "success" in html

    def test_trend_is_not_status(self) -> None:
        """A reduced error rate can have a positive status."""
        html = self.render_template(
            '{% load insight_tags %}{% metric_card label="Errors" value="0.5%" trend="down" '
            'status="Healthy" status_color="success" %}'
        )
        assert all(text in html for text in ("0.5%", "Decrease", "Healthy"))

    def test_invalid_configuration(self) -> None:
        """Reject unnamed metrics and invalid destinations."""
        with pytest.raises(ValueError, match="label"):
            MetricCardConfig(label="")
        with pytest.raises(ValueError, match="href"):
            MetricCardConfig(label="Requests", href="javascript:void(0)")
        with pytest.raises(ValueError, match="trend"):
            self.render_template('{% load insight_tags %}{% metric_card label="Waiting" trend="high" %}')
