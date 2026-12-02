# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Classes the package stylesheet guarantees to hosts and extensions without their own Tailwind build.

The list below is the contract from docs/design-system.md: a class leaves it in 3.0 at the earliest. Variants (md:,
hover:) and the raw Tailwind scale (p-2, w-24) are not part of it, even where package templates happen to put them
into the stylesheet.
"""

import re
from itertools import product
from pathlib import Path

import insight_ui

BUILT_CSS = Path(insight_ui.__file__).parent / "static" / "insight_ui" / "css" / "tailwind.css"

FAMILIES = ["primary", "secondary", "success", "warning", "danger", "info"]
SIZES = ["xs", "s", "m", "l", "xl"]
SPACING = [
    *("p", "px", "py", "pt", "pb", "ps", "pe"),
    *("m", "mx", "my", "mt", "mb", "ms", "me"),
    *("gap", "gap-x", "gap-y", "space-x", "space-y"),
]
LAYOUT = [
    *("block", "inline-block", "inline", "flex", "inline-flex", "grid", "hidden"),
    *("flex-row", "flex-col", "flex-wrap", "flex-1"),
    *(f"items-{value}" for value in ("start", "center", "end", "stretch", "baseline")),
    *(f"justify-{value}" for value in ("start", "center", "end", "between", "around", "evenly")),
    *(f"grid-cols-{count}" for count in range(1, 5)),
    *(f"text-{value}" for value in ("start", "center", "end")),
]

GUARANTEED = [
    *(f"{prefix}-insight-{family}" for prefix, family in product(("bg", "fill", "text"), FAMILIES)),
    *(f"text-insight-{family}-text" for family in FAMILIES),
    "text-insight-text-link",
    *(f"bg-insight-{role}" for role in ("base", "surface", "raised", "overlay")),
    *(f"border-insight-{role}" for role in ("surface", "raised", "overlay")),
    *(f"text-insight-{role}" for role in ("headline", "body", "muted", "disabled", "inverse")),
    *(f"shadow-insight-{shadow}" for shadow in ("subtle", "surface", "raised", "overlay", "focus")),
    *(f"shadow-(--shadow-insight-{shadow})" for shadow in ("subtle", "surface", "raised", "overlay")),
    *(f"{prefix}-insight-{size}" for prefix, size in product(SPACING, SIZES)),
    *(f"rounded-insight-{radius}" for radius in (*SIZES, "full", "control", "surface", "raised", "overlay")),
    *LAYOUT,
    *(f"{prefix}-{color}" for prefix, color in product(("bg", "border"), ("white", "black"))),
]


def has_rule(css: str, class_name: str) -> bool:
    """Whether the stylesheet has a rule for the class itself, not only for a variant of it."""
    selector = re.escape("." + re.sub(r"([^a-zA-Z0-9_-])", r"\\\1", class_name))
    # space-x and space-y style the children: :where(.space-y-insight-m > :not(:last-child)).
    return re.search(rf"^\s*(?:{selector} {{|:where\({selector} > )", css, re.MULTILINE) is not None


def test_guaranteed_classes_are_in_the_stylesheet() -> None:
    """Hosts and extensions use these classes without a build, so none may be missing from tailwind.css."""
    css = BUILT_CSS.read_text(encoding="utf-8")

    missing = [class_name for class_name in GUARANTEED if not has_rule(css, class_name)]

    assert missing == [], f"Missing in tailwind.css: {', '.join(missing)}. Add them with @source inline in input.css."
