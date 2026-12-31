# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Public Configs of the extension."""

from dataclasses import dataclass, field

__all__ = ["CardConfig"]


@dataclass(kw_only=True)
class CardConfig:
    """Config of the extension's card.

    Attributes:
        title: Heading of the card.
        items: Lines below the heading.
    """

    title: str = field(default="", metadata={"doc": "Heading of the card."})
    items: list[str] = field(default_factory=list, metadata={"doc": "Lines below the heading."})
