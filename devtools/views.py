# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Simple playground view for component development.

Edit the context dict below to test your component with different configurations.
"""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.clickjacking import xframe_options_sameorigin
from insight_ui.configs import ButtonConfig, MetricCardConfig


def playground(request: HttpRequest) -> HttpResponse:
    """Render the source-only preview controls, not the documentation catalog.

    Args:
        request: The current request.

    Returns:
        The page with the demo container around the component preview.

    """
    return render(request, "devtools/demo_container.html")


@xframe_options_sameorigin
def component_preview(request: HttpRequest) -> HttpResponse:
    """Render the component playground.

    Add your component configs here to preview them in the browser.
    The template renders these inside a demo container with viewport,
    RTL, and theme controls.

    Args:
        request: The current request.

    Returns:
        The preview page with the components of the context.

    """
    context = {
        "button": ButtonConfig(label="Example Button"),
        "requests": MetricCardConfig(
            label="Open requests", value="24", trend="up", trend_label="+12%", href="#requests"
        ),
    }
    return render(request, "devtools/component_preview.html", context)
