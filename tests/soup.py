# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Typed lookups in parsed HTML for the tests."""

from bs4 import Tag


def found(element: object) -> Tag:
    """Return the element a lookup must have found, failing the test if it found none.

    ``find``, ``select_one`` and child access such as ``tag.p`` return ``None`` when nothing matches. A test that
    uses the element right away expects it to be there.

    Args:
        element: The result of a BeautifulSoup lookup.

    Returns:
        The element.

    """
    assert isinstance(element, Tag), f"Expected an element, found {element!r}"
    return element


def attribute(element: Tag, name: str) -> str:
    """Return the value of an attribute that holds one text value, such as ``href`` or ``hx-vals``.

    BeautifulSoup types every attribute value as text or a list, because it splits ``class`` and a few other
    attributes into lists.

    Args:
        element: The element with the attribute.
        name: The attribute name.

    Returns:
        The attribute value.

    """
    value = element.get(name)
    assert isinstance(value, str), f"Expected one value for {name}, found {value!r}"
    return value
