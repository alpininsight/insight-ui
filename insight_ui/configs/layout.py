# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Configuration classes for layout components."""

from dataclasses import dataclass, field

from django.utils.translation import gettext_lazy as _

from insight_ui.configs.input import ButtonConfig
from insight_ui.configs.types import validate_nested_configs, validate_not_empty, validate_urls
from insight_ui.configs.utils import BadgeConfig


@dataclass(kw_only=True)
class PageHeaderConfig:
    """Configuration for the page_header component.

    Renders a page header with title and optional description.

    Attributes:
        title: The main page title, displayed prominently in primary color.
        chapter: Optional chapter displayed before the title in muted style.
        description: An optional description below the title.
        badges: Optional list of badges displayed below the description.
        buttons: Optional list of action buttons displayed below the badges.

    """

    __example__ = """
        PageHeaderConfig(
            title="Page Header",
            chapter="Insight UI",
            description="A header component for documentation pages.",
            badges=[BadgeConfig(label="New", color="success")],
            buttons=[ButtonConfig(label="Get Started", request_url="/start")],
        )
        """

    title: str = field(metadata={"doc": _("The main page title, displayed prominently in primary color.")})
    chapter: str = field(default="", metadata={"doc": _("Optional chapter displayed before the title in muted style.")})
    description: str | list[str] = field(default="", metadata={"doc": _("An optional description below the title.")})
    badges: list[BadgeConfig] = field(
        default_factory=list, metadata={"doc": _("Optional list of badges displayed below the description.")}
    )
    buttons: list[ButtonConfig] = field(
        default_factory=list, metadata={"doc": _("Optional list of action buttons displayed below the badges.")}
    )

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class ArticleConfig:
    """Configuration for the article component.

    Renders text in newspaper-style multi-column layout with responsive behavior.
    Uses CSS Container Queries to adapt column count based on available width.

    Attributes:
        content: The text content of the article; HTML only as a safe string (mark_safe, format_html).
        max_columns: Maximum number of columns (1-4). Fewer columns are shown on narrow containers.
        column_gap: The gap between the columns (CSS unit).
        title: An optional title above the article.
        fixed: Disable responsive behavior and always use max_columns.

    """

    __example__ = """
        ArticleConfig(
            title="About Us",
            content=mark_safe("<p>Our company was founded in...</p>"),
            max_columns=3,
            column_gap="2rem",
        )
        """

    content: str = field(
        metadata={"doc": _("The text content of the article; HTML only as a safe string (mark_safe, format_html).")}
    )
    max_columns: int = field(
        default=2, metadata={"doc": _("Maximum number of columns (1-4). Fewer columns are shown on narrow containers.")}
    )
    column_gap: str = field(default="2rem", metadata={"doc": _("The gap between the columns (CSS unit).")})
    title: str = field(default="", metadata={"doc": _("An optional title above the article.")})
    fixed: bool = field(default=False, metadata={"doc": _("Disable responsive behavior and always use max_columns.")})


@dataclass(kw_only=True)
class PageConfig:
    """
    Configuration for the page block tag.

    Block-level page container with consistent padding and optional height control.

    Attributes:
        padding: Inner padding size (xs|s|m|l|xl).
        height: Height behavior (auto|full|peek).

    """

    __example__ = """
        {% load layout_tags %}

        {# Standard - fits content #}
        {% page padding="l" %}
            <h1>Welcome</h1>
        {% endpage %}

        {# Full viewport height with centered content #}
        {% page height="full" %}
            {% vbox v_align="center" full_height=True %}
                <div>Vertically centered</div>
            {% endvbox %}
        {% endpage %}

        {# Peek - shows next section is coming #}
        {% page height="peek" %}
            <h1>Hero Section</h1>
        {% endpage %}
        """

    padding: str = field(default="m", metadata={"doc": _("Inner padding size (xs|s|m|l|xl).")})
    height: str = field(default="auto", metadata={"doc": _("Height behavior (auto|full|peek).")})


@dataclass(kw_only=True)
class HBoxConfig:
    """
    Configuration for the hbox block tag.

    Horizontal flex container (row direction).

    Attributes:
        gap: Space between children (xs|s|m|l|xl).
        padding: Inner padding (xs|s|m|l|xl). Optional.
        max_width: Maximum width (xs|s|m|l|xl|fit|full).
        full_height: Fill available height in parent container.
        h_align: Horizontal alignment (start|center|end|between|around|evenly).
        v_align: Vertical alignment (start|center|end|stretch|baseline).
        wrap: Allow flex items to wrap.

    """

    __example__ = """
        {% load layout_tags %}
        {% hbox gap="s" v_align="center" h_align="between" %}
            <span>Left</span>
            <span>Right</span>
        {% endhbox %}

        {# Fill parent height - useful inside page with height="full" #}
        {% hbox full_height=True %}
            {% vbox %}Column 1{% endvbox %}
            {% vbox %}Column 2{% endvbox %}
        {% endhbox %}

        {# With max width #}
        {% hbox max_width="m" class="mx-auto" %}
            <div>Centered container</div>
        {% endhbox %}
        """

    gap: str = field(default="m", metadata={"doc": _("Space between children (xs|s|m|l|xl).")})
    padding: str | None = field(default=None, metadata={"doc": _("Inner padding (xs|s|m|l|xl). Optional.")})
    max_width: str = field(default="full", metadata={"doc": _("Maximum width (xs|s|m|l|xl|fit|full).")})
    full_height: bool = field(default=False, metadata={"doc": _("Fill available height in parent container.")})
    h_align: str = field(
        default="start", metadata={"doc": _("Horizontal alignment (start|center|end|between|around|evenly).")}
    )
    v_align: str = field(
        default="stretch", metadata={"doc": _("Vertical alignment (start|center|end|stretch|baseline).")}
    )
    wrap: bool = field(default=False, metadata={"doc": _("Allow flex items to wrap.")})


@dataclass(kw_only=True)
class VBoxConfig:
    """
    Configuration for the vbox block tag.

    Vertical flex container (column direction).

    Attributes:
        gap: Space between children (xs|s|m|l|xl).
        padding: Inner padding (xs|s|m|l|xl). Optional.
        max_width: Maximum width (xs|s|m|l|xl|fit|full).
        full_height: Fill available height in parent container.
        h_align: Horizontal alignment (start|center|end|stretch|baseline).
        v_align: Vertical alignment (start|center|end|between|around|evenly).

    """

    __example__ = """
        {% load layout_tags %}
        {% vbox gap="m" h_align="stretch" %}
            <div>Top</div>
            <div>Bottom</div>
        {% endvbox %}

        {# Fill parent height and center content vertically #}
        {% vbox full_height=True v_align="center" %}
            <div>Vertically centered</div>
        {% endvbox %}

        {# With max width #}
        {% vbox max_width="l" class="mx-auto" %}
            <article>Content</article>
        {% endvbox %}
        """

    gap: str = field(default="m", metadata={"doc": _("Space between children (xs|s|m|l|xl).")})
    padding: str | None = field(default=None, metadata={"doc": _("Inner padding (xs|s|m|l|xl). Optional.")})
    max_width: str = field(default="full", metadata={"doc": _("Maximum width (xs|s|m|l|xl|fit|full).")})
    full_height: bool = field(default=False, metadata={"doc": _("Fill available height in parent container.")})
    h_align: str = field(
        default="stretch", metadata={"doc": _("Horizontal alignment (start|center|end|stretch|baseline).")}
    )
    v_align: str = field(
        default="start", metadata={"doc": _("Vertical alignment (start|center|end|between|around|evenly).")}
    )


@dataclass(kw_only=True)
class SpacerConfig:
    """
    Configuration for the spacer simple tag.

    Fixed-size spacer element.

    Attributes:
        size: Spacer size (xs|s|m|l|xl).

    """

    __example__ = """
        {% load layout_tags %}
        {% spacer size="l" %}
        """

    size: str = field(default="m", metadata={"doc": _("Spacer size (xs|s|m|l|xl).")})


@dataclass(kw_only=True)
class DividerConfig:
    """
    Configuration for the divider simple tag.

    Visual divider line.

    Attributes:
        direction: Orientation (horizontal|vertical).
        spacing: Spacing size (none|xs|s|m|l|xl).
        weight: Line thickness (thin|medium|thick).
        style: Line style (solid|dashed|dotted).
        label: Optional text label displayed in the center.

    """

    __example__ = """
        {% load layout_tags %}
        {% divider direction="horizontal" spacing="m" weight="thin" style="solid" %}
        {% divider label="or" %}
        """

    direction: str = field(default="horizontal", metadata={"doc": _("Orientation (horizontal|vertical).")})
    spacing: str = field(default="m", metadata={"doc": _("Spacing size (none|xs|s|m|l|xl).")})
    weight: str = field(default="thin", metadata={"doc": _("Line thickness (thin|medium|thick).")})
    style: str = field(default="solid", metadata={"doc": _("Line style (solid|dashed|dotted).")})
    label: str = field(default="", metadata={"doc": _("Optional text label displayed in the center.")})


@dataclass(kw_only=True)
class SectionConfig:
    """
    Configuration for the section block tag.

    Semantic section container for content groupings.
    Renders a ``<section>`` element for proper document semantics and accessibility.

    Attributes:
        id: Anchor ID for navigation (adds scroll-mt-24 for fixed navbar offset).
        gap: Space between children (xs|s|m|l|xl).
        aria_label: Accessible label for the section.
        aria_labelledby: ID of element that labels this section.

    """

    __example__ = """
        {% load layout_tags %}

        {% section id="installation" gap="m" %}
            <h2>Installation</h2>
            <p>Follow these steps...</p>
        {% endsection %}

        {# With accessibility label #}
        {% section id="features" aria_label="Product features" %}
            ...
        {% endsection %}
        """

    id: str = field(
        default="", metadata={"doc": _("Anchor ID for navigation (adds scroll-mt-24 for fixed navbar offset).")}
    )
    gap: str = field(default="m", metadata={"doc": _("Space between children (xs|s|m|l|xl).")})
    aria_label: str = field(default="", metadata={"doc": _("Accessible label for the section.")})
    aria_labelledby: str = field(default="", metadata={"doc": _("ID of element that labels this section.")})


@dataclass(kw_only=True)
class SurfaceConfig:
    """
    Configuration for the surface block tag.

    Styled container with background, border, and optional shadow.
    When ``href`` is provided, renders as a clickable ``<a>`` element with hover effects.

    Attributes:
        variant: Visual style (surface|raised|outline).
        padding: Inner padding (xs|s|m|l|xl).
        radius: Border radius (xs|s|m|l|xl|none).
        id: HTML id attribute for anchor links and JavaScript targeting.
        href: URL for clickable surface (renders as <a> instead of <div>).
        external: Open link in new tab (only when href is set).

    """

    __example__ = """
        {% load layout_tags %}

        {# Static container #}
        {% surface variant="raised" padding="l" %}
            <h3>Card Title</h3>
            <p>Content here</p>
        {% endsurface %}

        {# Clickable surface (renders as <a>) #}
        {% surface href="/components" padding="m" %}
            <span class="group-hover:text-insight-primary">Browse Components</span>
        {% endsurface %}

        {# External link #}
        {% surface href="https://example.com" external=True %}
            External Resource
        {% endsurface %}
        """

    variant: str = field(default="surface", metadata={"doc": _("Visual style (surface|raised|outline).")})
    padding: str = field(default="m", metadata={"doc": _("Inner padding (xs|s|m|l|xl).")})
    radius: str = field(default="m", metadata={"doc": _("Border radius (xs|s|m|l|xl|none).")})
    id: str = field(default="", metadata={"doc": _("HTML id attribute for anchor links and JavaScript targeting.")})
    href: str = field(default="", metadata={"doc": _("URL for clickable surface (renders as <a> instead of <div>).")})
    external: bool = field(default=False, metadata={"doc": _("Open link in new tab (only when href is set).")})

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow."""
        validate_urls(self)


@dataclass(kw_only=True)
class GridConfig:
    """
    Configuration for the grid block tag.

    CSS Grid container with responsive or auto-fit columns.
    Uses CSS Container Queries for responsive behavior, so breakpoints are based
    on container width rather than viewport width.

    Attributes:
        cols: Number of columns (1-6). If not set, uses auto-fit mode.
        gap: Space between grid items (xs|s|m|l|xl).
        min: Minimum item width for auto-fit mode (any CSS unit: px, rem, em, etc.).
        fixed: Disable responsive breakpoints (always use exact column count).

    """

    __example__ = """
        {% load layout_tags %}

        {# Auto-fit mode - items wrap based on available space #}
        {% grid gap="l" %}
            <div>Item 1</div>
            <div>Item 2</div>
        {% endgrid %}

        {# Auto-fit with custom minimum width #}
        {% grid min="15rem" gap="m" %}
            ...
        {% endgrid %}

        {# Fixed columns with responsive breakpoints (adapts to container width) #}
        {% grid cols=3 gap="m" %}
            ...
        {% endgrid %}

        {# Fixed columns without responsive behavior (always 4 columns) #}
        {% grid cols=4 fixed=True %}
            ...
        {% endgrid %}
        """

    cols: int | None = field(
        default=None, metadata={"doc": _("Number of columns (1-6). If not set, uses auto-fit mode.")}
    )
    gap: str = field(default="m", metadata={"doc": _("Space between grid items (xs|s|m|l|xl).")})
    min: str = field(
        default="250px", metadata={"doc": _("Minimum item width for auto-fit mode (any CSS unit: px, rem, em, etc.).")}
    )
    fixed: bool = field(
        default=False, metadata={"doc": _("Disable responsive breakpoints (always use exact column count).")}
    )


@dataclass(kw_only=True)
class HeroConfig:
    """Configuration for the hero component.

    Renders a prominent banner section.

    Attributes:
        title: Title of the Hero section.
        subtitle: Subtitle of the Hero section, displayed below the title.
        description: Description of the Hero section, displayed below the title and subtitle.
        cta_primary: Primary 'Call-to-Action' button.
        cta_secondary: Secondary 'Call-to-Action' button.
        background_image_url: URL of the background image.
        badge: A badge with icon and text.

    """

    __example__ = """
        HeroConfig(
            title="Welcome to Our Platform",
            subtitle="The Future of Web Development",
            description="Build amazing applications with modern tools.",
            cta_primary=ButtonConfig(label="Get Started", request_url="/signup/", color="primary"),
            cta_secondary=ButtonConfig(label="Learn More", request_url="/docs/", color="secondary"),
            badge=BadgeConfig(text="New!", icon=IconConfig(name="sparkles")),
        )
        """

    title: str = field(default="", metadata={"doc": _("Title of the Hero section.")})
    subtitle: str = field(default="", metadata={"doc": _("Subtitle of the Hero section, displayed below the title.")})
    description: str = field(
        default="", metadata={"doc": _("Description of the Hero section, displayed below the title and subtitle.")}
    )
    cta_primary: ButtonConfig | None = field(default=None, metadata={"doc": _("Primary 'Call-to-Action' button.")})
    cta_secondary: ButtonConfig | None = field(default=None, metadata={"doc": _("Secondary 'Call-to-Action' button.")})
    background_image_url: str = field(default="", metadata={"doc": _("URL of the background image.")})
    badge: BadgeConfig | None = field(default=None, metadata={"doc": _("A badge with icon and text.")})

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow."""
        validate_nested_configs(self)
        validate_urls(self)


@dataclass(kw_only=True)
class ModalConfig:
    """
    Configuration for the modal block tag.

    Modal dialog container with customizable content. The modal structure
    (backdrop, centering, close button) is handled automatically while the user
    provides the actual content.

    Attributes:
        id: Unique ID for JavaScript targeting (data-insight-modal).
        title: Optional heading displayed in the modal header.
        width: Maximum width in rem units.
        show_close: Show the close button in the header.

    """

    __example__ = """
        {% load layout_tags %}

        {# Basic modal with title #}
        {% modal id="confirm-delete" title="Confirm Deletion" %}
            <p>Are you sure you want to delete this item?</p>
            {% hbox gap="s" h_align="end" %}
                {% button label="Cancel" color="secondary" data_insight_dismiss="modal" %}
                {% button label="Delete" color="danger" %}
            {% endhbox %}
        {% endmodal %}

        {# Modal without title (custom header) #}
        {% modal id="custom-modal" width=48 %}
            <div class="text-center">
                <h2>Custom Header</h2>
                <p>Full control over content</p>
            </div>
        {% endmodal %}

        {# Trigger modal from a button #}
        {% button label="Open Modal" data_insight_modal="confirm-delete" %}
        """

    id: str = field(metadata={"doc": _("Unique ID for JavaScript targeting (data-insight-modal).")})
    title: str = field(default="", metadata={"doc": _("Optional heading displayed in the modal header.")})
    width: int = field(default=32, metadata={"doc": _("Maximum width in rem units.")})
    show_close: bool = field(default=True, metadata={"doc": _("Show the close button in the header.")})

    def __post_init__(self) -> None:
        """Reject empty values for fields that identify or locate the component."""
        validate_not_empty(self, "id")


@dataclass(kw_only=True)
class ListConfig:
    """
    Configuration for the list block tag.

    Semantic list container with flexible layout options.
    Creates accessible ``<ul>`` or ``<ol>`` elements with consistent styling.
    Use with ``{% listitem %}`` tags for each list entry.

    Attributes:
        horizontal: Use horizontal layout instead of vertical (default).
        gap: Spacing between items (xs|s|m|l|xl).
        ordered: Use ``<ol>`` instead of ``<ul>``.
        marker: List marker style (none|disc|circle|square|decimal|decimal-leading-zero).
        marker_position: Marker position (inside|outside).
        aria_label: Accessible label for the list.

    """

    __example__ = """
        {% load layout_tags %}

        {# Basic vertical list (default) #}
        {% list gap="m" %}
            {% listitem %}First item{% endlistitem %}
            {% listitem %}Second item{% endlistitem %}
        {% endlist %}

        {# Horizontal list with disc markers #}
        {% list horizontal gap="s" marker="disc" %}
            {% listitem %}One{% endlistitem %}
            {% listitem %}Two{% endlistitem %}
            {% listitem %}Three{% endlistitem %}
        {% endlist %}

        {# Ordered list with decimal markers #}
        {% list ordered marker="decimal" marker_position="outside" %}
            {% listitem %}Step one{% endlistitem %}
            {% listitem %}Step two{% endlistitem %}
        {% endlist %}

        {# Accessible list with aria-label #}
        {% list aria_label="Navigation options" %}
            {% listitem %}{% surface %}Dashboard{% endsurface %}{% endlistitem %}
            {% listitem %}{% surface %}Settings{% endsurface %}{% endlistitem %}
        {% endlist %}
        """

    horizontal: bool = field(default=False, metadata={"doc": _("Use horizontal layout instead of vertical (default).")})
    gap: str = field(default="m", metadata={"doc": _("Spacing between items (xs|s|m|l|xl).")})
    ordered: bool = field(default=False, metadata={"doc": _("Use ``<ol>`` instead of ``<ul>``.")})
    marker: str = field(
        default="none", metadata={"doc": _("List marker style (none|disc|circle|square|decimal|decimal-leading-zero).")}
    )
    marker_position: str = field(default="inside", metadata={"doc": _("Marker position (inside|outside).")})
    aria_label: str = field(default="", metadata={"doc": _("Accessible label for the list.")})


@dataclass(kw_only=True)
class ListItemConfig:
    """
    Configuration for the listitem block tag.

    Single item within a list container. Wraps content in a semantic ``<li>`` element.

    Attributes:
        css_class: Additional CSS classes for the list item.

    """

    __example__ = """
        {% load layout_tags %}

        {% list %}
            {% listitem %}First item{% endlistitem %}
            {% listitem class="font-bold" %}Highlighted item{% endlistitem %}
        {% endlist %}
        """

    css_class: str = field(default="", metadata={"doc": _("Additional CSS classes for the list item.")})
