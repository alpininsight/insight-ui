# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Template tags of the extension.

Annotations stay text, the Config is named through its module, and some types exist only for type checkers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from django import template
from insight_ui.configs import UNSET, Unset, build_config

from tests.insight_ui.unit.extension import configs

if TYPE_CHECKING:
    from collections.abc import Sequence

register = template.Library()


@register.simple_tag
def card(
    config: configs.CardConfig | None = None, *, title: str | Unset = UNSET, items: Sequence[str] | Unset = UNSET
) -> str:
    """Render the card title.

    Args:
        config: The card config; keyword arguments override its fields.
        title: The card title.
        items: The card items.

    Returns:
        The title of the built config.

    """
    return build_config(configs.CardConfig, config, title=title, items=items).title
