# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Configuration classes for utility components (diffs, charts, maps, etc.)."""

import warnings
from dataclasses import dataclass, field
from typing import cast

from django.utils.translation import gettext_lazy as _

from insight_ui.configs.base import HtmxConfig, IconConfig
from insight_ui.configs.input import ButtonConfig
from insight_ui.configs.types import (
    WEBSOCKET_URL_SCHEMES,
    ColorType,
    CornerPosition,
    GeoMapMarkerType,
    InlinePosition,
    Severity,
    Size,
    validate_color_type,
    validate_corner_position,
    validate_geo_map_marker_type,
    validate_inline_position,
    validate_nested_configs,
    validate_not_empty,
    validate_severity,
    validate_size,
    validate_urls,
)


@dataclass(kw_only=True)
class InfoboxConfig:
    """Configuration for the infobox component.

    Renders a bordered information box (less prominent than alert).

    Attributes:
        message: Descriptive message.
        severity: Severity of the message.

    """

    __example__ = """
        InfoboxConfig(
            message="Tip: You can drag and drop files here.",
            severity="info",
        )
        """

    message: str = field(metadata={"doc": _("Descriptive message.")})
    severity: Severity = field(default="info", metadata={"doc": _("Severity of the message.")})

    def __post_init__(self) -> None:
        """Validate severity after initialization."""
        validate_severity(self.severity)


@dataclass(kw_only=True)
class LegalNoticeConfig:
    """Configuration for the legal_notice component.

    Renders a compact copyright and legal notice line.

    Attributes:
        year: Typically the current year (not strictly required).
        holder: The copyright holder.
        source_label: Optional label for the source code model, for example Open Source.
        license_text: Optional license label, for example AGPL-3.0.
        license_url: Optional URL for the license label.
        separator: Separator between legal metadata parts.
        rights_text: Optional rights statement.
        version: Optional version string, for example v1.2.3.
        holder_url: Optional destination for the copyright holder's name.
        holder_logo: Optional logo before the holder's name; use empty alt text when decorative.

    """

    __example__ = """
        LegalNoticeConfig(
            year=2026,
            holder="Alpin Insight Solutions GmbH",
            source_label="Open Source",
            license_text="AGPL-3.0",
            license_url="https://github.com/org/repo/blob/main/LICENSE",
            version="v1.0.0",
            holder_url="https://company.example/",
        )
        """

    year: int | str = field(default="", metadata={"doc": _("Typically the current year (not strictly required).")})
    holder: str = field(default="", metadata={"doc": _("The copyright holder.")})
    source_label: str = field(
        default="", metadata={"doc": _("Optional label for the source code model, for example Open Source.")}
    )
    license_text: str = field(default="", metadata={"doc": _("Optional license label, for example AGPL-3.0.")})
    license_url: str = field(default="", metadata={"doc": _("Optional URL for the license label.")})
    separator: str = field(
        default="\u00b7", metadata={"doc": _("Separator between legal metadata parts.")}
    )  # Middle dot
    rights_text: str = field(default="", metadata={"doc": _("Optional rights statement.")})
    version: str = field(default="", metadata={"doc": _("Optional version string, for example v1.2.3.")})
    holder_url: str = field(default="", metadata={"doc": _("Optional destination for the copyright holder's name.")})
    holder_logo: "LogoConfig | None" = field(
        default=None,
        metadata={"doc": _("Optional logo before the holder's name; use empty alt text when decorative.")},
    )

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow."""
        validate_nested_configs(self)
        validate_urls(self)


@dataclass(kw_only=True)
class LogoConfig:
    """Configuration for the logo component.

    Renders a brand logo as an image, SVG, or icon.

    Attributes:
        url: Static, absolute, root-relative, or data URL for image/svg logos.
        url_dark: Optional dark-theme URL for image/svg logos.
        alt: Accessible text. Empty values make image/svg logos decorative.
        icon: Icon configuration used when type is 'icon'.
        icon_name: Icon name (alternative to icon config).
        icon_size: Icon size (alternative to icon config).
        height: CSS height for image/svg logos.
        width: Optional CSS width for image/svg logos.

    """

    __example__ = """
        LogoConfig(
            url="img/logo.svg",
            url_dark="img/logo-dark.svg",
            alt="Company Logo",
            height="2rem",
        )
        """

    url: str = field(
        default="", metadata={"doc": _("Static, absolute, root-relative, or data URL for image/svg logos.")}
    )
    url_dark: str = field(default="", metadata={"doc": _("Optional dark-theme URL for image/svg logos.")})
    alt: str = field(default="", metadata={"doc": _("Accessible text. Empty values make image/svg logos decorative.")})
    icon: IconConfig | None = field(default=None, metadata={"doc": _("Icon configuration used when type is 'icon'.")})
    icon_name: str = field(default="", metadata={"doc": _("Icon name (alternative to icon config).")})
    icon_size: str = field(default="", metadata={"doc": _("Icon size (alternative to icon config).")})
    height: str = field(default="2rem", metadata={"doc": _("CSS height for image/svg logos.")})
    width: str = field(default="", metadata={"doc": _("Optional CSS width for image/svg logos.")})

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow."""
        validate_nested_configs(self)
        validate_urls(self)


@dataclass(kw_only=True)
class BrandMarkConfig:
    """Configuration for the brand_mark component.

    Renders a public Insight UI icon plus a two-tone wordmark.

    Attributes:
        primary_text: First part of the wordmark.
        secondary_text: Second part of the wordmark.
        primary_text_color: CSS class for primary text color.
        secondary_text_color: CSS class for secondary text color.
        logo: Optional logo shown before or after the wordmark.
        logo_position: Logo position, either 'start' or 'end'.
        css_class: Optional CSS classes for the root element.

    """

    __example__ = """
        BrandMarkConfig(
            primary_text="Insight",
            secondary_text="UI",
            primary_text_color="text-insight-headline",
            secondary_text_color="text-insight-secondary-text",
            logo=LogoConfig(
                url="img/logo.svg",
                url_dark="img/logo-dark.svg",
                alt="Company Logo",
                height="2rem",
            ),
        )
        """

    primary_text: str = field(default="", metadata={"doc": _("First part of the wordmark.")})
    secondary_text: str = field(default="", metadata={"doc": _("Second part of the wordmark.")})
    primary_text_color: str = field(
        default="text-insight-headline", metadata={"doc": _("CSS class for primary text color.")}
    )
    secondary_text_color: str = field(
        default="text-insight-secondary-text", metadata={"doc": _("CSS class for secondary text color.")}
    )
    logo: LogoConfig | None = field(
        default=None, metadata={"doc": _("Optional logo shown before or after the wordmark.")}
    )
    logo_position: InlinePosition = field(
        default="start", metadata={"doc": _("Logo position, either 'start' or 'end'.")}
    )
    css_class: str = field(default="", metadata={"doc": _("Optional CSS classes for the root element.")})

    def __post_init__(self) -> None:
        """Validate logo_position after initialization."""
        validate_nested_configs(self)
        validate_inline_position(self.logo_position, "logo_position")


@dataclass(kw_only=True)
class StatusScreenConfig:
    """Configuration for the status_screen component.

    Renders a centered full-page status view from reusable Insight UI building blocks.

    Attributes:
        title: Main title of the status screen.
        description: Supporting status description.
        severity: Severity of the status.
        brand: Optional brand mark shown above the card.
        notice_title: Optional notice heading.
        notice: Optional notice text.
        primary_action: Primary button action.
        secondary_action: Secondary button action.
        actions: Additional button actions.
        css_class: Optional CSS classes for the outer section.
        card_css_class: Optional CSS classes for the status card.

    """

    __example__ = """
        StatusScreenConfig(
            title="Sign-in failed",
            description="The SSO process could not be completed.",
            severity="error",
            notice_title="What happened?",
            notice="Please try again or contact support if the issue persists.",
            primary_action=ButtonConfig(label="Try again", request_url="/login/", color="primary"),
            secondary_action=ButtonConfig(label="Back to start", request_url="/", color="secondary"),
        )
        """

    title: str = field(metadata={"doc": _("Main title of the status screen.")})
    description: str | list[str] = field(default="", metadata={"doc": _("Supporting status description.")})
    severity: Severity = field(default="info", metadata={"doc": _("Severity of the status.")})
    brand: BrandMarkConfig | None = field(
        default=None, metadata={"doc": _("Optional brand mark shown above the card.")}
    )
    notice_title: str = field(default="", metadata={"doc": _("Optional notice heading.")})
    notice: str = field(default="", metadata={"doc": _("Optional notice text.")})
    primary_action: ButtonConfig | None = field(default=None, metadata={"doc": _("Primary button action.")})
    secondary_action: ButtonConfig | None = field(default=None, metadata={"doc": _("Secondary button action.")})
    actions: list[ButtonConfig] = field(default_factory=list, metadata={"doc": _("Additional button actions.")})
    css_class: str = field(default="", metadata={"doc": _("Optional CSS classes for the outer section.")})
    card_css_class: str = field(default="", metadata={"doc": _("Optional CSS classes for the status card.")})

    def __post_init__(self) -> None:
        """Validate severity after initialization."""
        validate_nested_configs(self)
        validate_severity(self.severity)


@dataclass(kw_only=True)
class CornerRibbonConfig:
    """Configuration for the corner_ribbon component.

    Renders a decorative diagonal ribbon in a browser corner.

    Attributes:
        text: The text displayed in the ribbon; also the name screen readers announce.
        position: Corner position: 'top-right', 'top-left', 'bottom-right', 'bottom-left'.
        color: Fill color of the ribbon; the text uses the matching foreground color.
        request_url: Optional URL that turns the ribbon into a link.

    """

    __example__ = """
        CornerRibbonConfig(
            text="Beta",
            position="top-right",
            color="warning",
            request_url="/beta",
        )
        """

    text: str = field(metadata={"doc": _("The text displayed in the ribbon; also the name screen readers announce.")})
    position: CornerPosition = field(
        default="top-right",
        metadata={"doc": _("Corner position: 'top-right', 'top-left', 'bottom-right', 'bottom-left'.")},
    )
    color: ColorType = field(
        default="primary",
        metadata={"doc": _("Fill color of the ribbon; the text uses the matching foreground color.")},
    )
    request_url: str = field(
        default="",
        metadata={"doc": _("Optional URL that turns the ribbon into a link.")},
    )

    def __post_init__(self) -> None:
        """Validate position and color after initialization."""
        validate_urls(self)
        validate_corner_position(self.position, "position")
        validate_color_type(self.color, "color")


@dataclass(kw_only=True)
class ProgressBarConfig:
    """Configuration for a simple progress bar with optional auto-update modes.

    Attributes:
        tag_id: Unique ID for JavaScript/CSS targeting.
        label: Optional heading/title for the progress bar.
        request_url: URL to poll for progress updates. Expected JSON: {"value": 75}.
        interval: Polling interval in milliseconds.
        sse_url: Server-Sent Events URL for real-time progress updates.
        min_value: Minimum value.
        max_value: Maximum value.
        value: Current progress in percent.
        show_value: Whether to display the value as text.
        hide_on_complete: Hide progress bar when reaching max_value.
        complete_delay: Delay in ms before hiding after completion.
        stop_on_error: Stop polling/SSE when an error is received.
        show_cancel: Show a cancel button during progress.
        cancel_label: Label for the cancel button.
        cancel_url: Optional URL to call when cancelling (POST request).
        show_retry: Show a retry button when an error occurs.
        retry_label: Label for the retry button.

    JSON Response Format:
        {
            "value": 75,
            "label": "Uploading...",      // Optional: update label
            "error": "Connection lost",   // Optional: show error message
            "complete": true              // Optional: signal completion
        }

    """

    __example__ = """
        # Static progress bar
        ProgressBarConfig(
            tag_id="download",
            label="Download Progress",
            value=97,
            show_value=True,
        )

        # Auto-updating via polling with cancel button
        ProgressBarConfig(
            tag_id="server-task",
            label="Processing...",
            request_url="/api/task/123/progress/",
            interval=500,
            show_cancel=True,
            cancel_url="/api/task/123/cancel/",
        )

        # With retry on error
        ProgressBarConfig(
            tag_id="upload",
            label="Uploading...",
            request_url="/api/upload/progress/",
            show_retry=True,
        )
        """

    tag_id: str = field(default="", metadata={"doc": _("Unique ID for JavaScript/CSS targeting.")})
    label: str = field(default="", metadata={"doc": _("Optional heading/title for the progress bar.")})
    request_url: str = field(
        default="", metadata={"doc": _('URL to poll for progress updates. Expected JSON: {"value": 75}.')}
    )
    interval: int = field(default=1000, metadata={"doc": _("Polling interval in milliseconds.")})
    sse_url: str = field(default="", metadata={"doc": _("Server-Sent Events URL for real-time progress updates.")})
    min_value: int = field(default=0, metadata={"doc": _("Minimum value.")})
    max_value: int = field(default=100, metadata={"doc": _("Maximum value.")})
    value: int = field(default=0, metadata={"doc": _("Current progress in percent.")})
    show_value: bool = field(default=True, metadata={"doc": _("Whether to display the value as text.")})
    hide_on_complete: bool = field(default=False, metadata={"doc": _("Hide progress bar when reaching max_value.")})
    complete_delay: int = field(default=500, metadata={"doc": _("Delay in ms before hiding after completion.")})
    stop_on_error: bool = field(default=False, metadata={"doc": _("Stop polling/SSE when an error is received.")})
    show_cancel: bool = field(default=False, metadata={"doc": _("Show a cancel button during progress.")})
    cancel_label: str = field(default="", metadata={"doc": _("Label for the cancel button.")})
    cancel_url: str = field(default="", metadata={"doc": _("Optional URL to call when cancelling (POST request).")})
    show_retry: bool = field(default=False, metadata={"doc": _("Show a retry button when an error occurs.")})
    retry_label: str = field(default="", metadata={"doc": _("Label for the retry button.")})

    def __post_init__(self) -> None:
        """Warn if both request_url and sse_url are set, since sse_url silently takes priority."""
        validate_urls(self)
        if self.request_url and self.sse_url:
            identifier = self.tag_id or self.label or "(unnamed)"
            warnings.warn(
                f"ProgressBarConfig {identifier} has both 'request_url' and 'sse_url' set. "
                "'sse_url' takes priority and 'request_url' will be ignored. Use only one.",
                UserWarning,
                stacklevel=2,
            )


@dataclass(kw_only=True)
class GeoMapMarkerConfig:
    """Configuration for a marker on a geo map.

    Attributes:
        title: Marker title/label.
        lat: Latitude coordinate.
        lon: Longitude coordinate.
        description: Optional popup description.
        value: Optional numeric value (for circle markers).

    """

    __example__ = """
        GeoMapMarkerConfig(title="HQ", lat=52.52, lon=13.405)
        """

    title: str = field(metadata={"doc": _("Marker title/label.")})
    lat: float = field(metadata={"doc": _("Latitude coordinate.")})
    lon: float = field(metadata={"doc": _("Longitude coordinate.")})
    description: str = field(default="", metadata={"doc": _("Optional popup description.")})
    value: int | float | None = field(default=None, metadata={"doc": _("Optional numeric value (for circle markers).")})


@dataclass(kw_only=True)
class GeoMapDatasetConfig:
    """Configuration for a dataset layer on a geo map.

    Attributes:
        name: Dataset name.
        type: Marker type ('marker' or 'circle').
        data: List of marker configurations.
        min: Minimum value for circle scaling.
        max: Maximum value for circle scaling.

    """

    __example__ = """
        GeoMapDatasetConfig(
            name="population",
            type="circle",
            min=100000,
            max=5000000,
            data=[
                GeoMapMarkerConfig(title="Berlin", lat=52.52, lon=13.405, value=3769000),
                GeoMapMarkerConfig(title="Munich", lat=48.135, lon=11.582, value=1488000),
            ],
        )
        """

    name: str = field(metadata={"doc": _("Dataset name.")})
    type: GeoMapMarkerType = field(default="marker", metadata={"doc": _("Marker type ('marker' or 'circle').")})
    data: list[GeoMapMarkerConfig] = field(default_factory=list, metadata={"doc": _("List of marker configurations.")})
    min: int | float = field(default=0, metadata={"doc": _("Minimum value for circle scaling.")})
    max: int | float = field(default=100, metadata={"doc": _("Maximum value for circle scaling.")})

    def __post_init__(self) -> None:
        """Validate type after initialization."""
        validate_nested_configs(self)
        validate_geo_map_marker_type(self.type, "type")


@dataclass(kw_only=True)
class GeoMapConfig:
    """Configuration for the geo_map component.

    Renders an interactive Leaflet map.

    Attributes:
        initial_coords: Starting map center [lat, lon].
        initial_zoom: Starting zoom level.
        map_height: The height of the map in 'rem'.
        datasets: List of data layers to display.
        aria_label: Accessible label describing the map's purpose.
        tag_id: Unique ID of the map; give each map on a page its own.

    """

    __example__ = """
        GeoMapConfig(
            initial_coords=[52.52, 13.405],
            initial_zoom=10,
            aria_label="Standorte unserer Filialen in Deutschland",
            datasets=[
                GeoMapDatasetConfig(
                    name="offices",
                    type="marker",
                    data=[
                        GeoMapMarkerConfig(title="HQ", lat=52.52, lon=13.405),
                    ],
                ),
            ],
        )
        """

    initial_coords: list[float] = field(
        default_factory=lambda: [52.52, 13.405], metadata={"doc": _("Starting map center [lat, lon].")}
    )
    initial_zoom: int = field(default=8, metadata={"doc": _("Starting zoom level.")})
    map_height: int = field(default=36, metadata={"doc": _("The height of the map in 'rem'.")})
    datasets: list[GeoMapDatasetConfig] = field(
        default_factory=list, metadata={"doc": _("List of data layers to display.")}
    )
    # The lazy translation renders like a str, as do the lazy texts callers pass to str fields.
    aria_label: str = field(
        default=cast("str", _("Interactive map")), metadata={"doc": _("Accessible label describing the map's purpose.")}
    )
    tag_id: str = field(default="map", metadata={"doc": _("Unique ID of the map; give each map on a page its own.")})

    def __post_init__(self) -> None:
        """Require an ID for the map element."""
        validate_nested_configs(self)
        validate_not_empty(self, "tag_id")


@dataclass(kw_only=True)
class ChartSeriesConfig:
    """Configuration for a chart data series.

    Attributes:
        name: Series name (shown in legend).
        data: Data points for this series.

    """

    # NOTE: This config is currently no in use!

    name: str = field(metadata={"doc": _("Series name (shown in legend).")})
    data: list[int | float] = field(metadata={"doc": _("Data points for this series.")})


@dataclass(kw_only=True)
class ChartDatasetConfig:
    """Configuration for chart data.

    Attributes:
        title: Chart title.
        x_axis_legend: Labels for X-axis categories.
        series: Series names (for legend).
        data: Data for each series (list of lists).

    """

    __example__ = """
        ChartDatasetConfig(
            title="Weekly Sales",
            x_axis_legend=["Mon", "Tue", "Wed", "Thu", "Fri"],
            series=["Online", "In-Store"],
            data=[
                [120, 150, 180, 130, 200],  # Online
                [80, 90, 110, 100, 120],    # In-Store
            ],
        )
        """

    title: str = field(default="", metadata={"doc": _("Chart title.")})
    x_axis_legend: list[str] = field(default_factory=list, metadata={"doc": _("Labels for X-axis categories.")})
    series: list[str] = field(default_factory=list, metadata={"doc": _("Series names (for legend).")})
    data: list[list[int | float]] = field(
        default_factory=list, metadata={"doc": _("Data for each series (list of lists).")}
    )


@dataclass(kw_only=True)
class ChartConfig:
    """Configuration for chart components (e.g. bar_chart, line_chart).

    Renders a chart with Apache ECharts.

    Attributes:
        tag_id: Unique ID for the chart element.
        dataset: Chart data and configuration.
        chart_height: Height of the chart in 'rem'.
        aria_label: Accessible label describing the chart's purpose.
        show_decal: Show decal patterns for colorblind accessibility.

    """

    __example__ = """
        ChartConfig(
            tag_id="sales-chart",
            dataset=ChartDatasetConfig(
                title="Monthly Sales",
                x_axis_legend=["Jan", "Feb", "Mar"],
                series=["Product A", "Product B"],
                data=[[100, 150, 200], [80, 120, 160]],
            ),
            chart_height=24,
            aria_label="Bar chart showing monthly sales for Product A and B",
        )
        """

    tag_id: str = field(metadata={"doc": _("Unique ID for the chart element.")})
    dataset: ChartDatasetConfig = field(
        default_factory=ChartDatasetConfig, metadata={"doc": _("Chart data and configuration.")}
    )
    chart_height: int = field(default=24, metadata={"doc": _("Height of the chart in 'rem'.")})
    aria_label: str = field(default="", metadata={"doc": _("Accessible label describing the chart's purpose.")})
    show_decal: bool = field(default=True, metadata={"doc": _("Show decal patterns for colorblind accessibility.")})

    def __post_init__(self) -> None:
        """Reject empty values for fields that identify or locate the component."""
        validate_nested_configs(self)
        validate_not_empty(self, "tag_id")


@dataclass(kw_only=True)
class LiveContentConfig:
    """Configuration for the live_content component.

    Renders a container that auto-refreshes via HTMX polling. The updates stay out of the
    global loading bar unless htmx sets show_global_loading_indicator=True.

    Attributes:
        request_url: URL for content updates.
        tag_id: Unique ID for JavaScript/CSS targeting.
        interval: Update interval in seconds.
        initial_content: Initial content before first update.
        htmx: Shared request options such as target, swap method or vals.

    """

    __example__ = """
        LiveContentConfig(
            request_url="/api/stats/",
            tag_id="live-stats",
            interval=30,
            initial_content="Loading...",
        )
        """

    request_url: str = field(metadata={"doc": _("URL for content updates.")})
    tag_id: str = field(default="", metadata={"doc": _("Unique ID for JavaScript/CSS targeting.")})
    interval: int = field(default=10, metadata={"doc": _("Update interval in seconds.")})
    initial_content: str = field(default="", metadata={"doc": _("Initial content before first update.")})
    htmx: HtmxConfig | None = field(
        default=None, metadata={"doc": _("Shared request options such as target, swap method or vals.")}
    )

    def __post_init__(self) -> None:
        """Reject empty values for fields that identify or locate the component."""
        validate_nested_configs(self)
        validate_urls(self)
        validate_not_empty(self, "request_url")


@dataclass(kw_only=True)
class WebSocketConfig:
    """Configuration for the websocket component.

    Renders a WebSocket-connected container using HTMX ws extension.

    Attributes:
        request_url: WebSocket endpoint URL.
        tag_id: Container ID for targeting sub-elements by ID (e.g. via HTMX out-of-band swaps). Optional; without it the connection still works but the server cannot target specific sub-elements by ID.
        initial_content: Initial content.

    """

    __example__ = """
        WebSocketConfig(
            request_url="/ws/chat/",
            tag_id="chat-stream",
            initial_content="Connecting...",
        )
        """

    request_url: str = field(metadata={"doc": _("WebSocket endpoint URL.")})
    tag_id: str = field(
        default="",
        metadata={
            "doc": _(
                "Container ID for targeting sub-elements by ID (e.g. via HTMX out-of-band swaps). "
                "Optional; without it the connection still works but the server cannot target specific "
                "sub-elements by ID."
            )
        },
    )
    initial_content: str = field(default="", metadata={"doc": _("Initial content.")})

    def __post_init__(self) -> None:
        """Reject empty values for fields that identify or locate the component."""
        validate_urls(self, request_url=WEBSOCKET_URL_SCHEMES)
        validate_not_empty(self, "request_url")


@dataclass(kw_only=True)
class BadgeConfig:
    """Configuration for a badge element.

    Used in hero sections and other components.

    Attributes:
        label: Badge label.
        icon: An optional icon displayed before the text.
        icon_end: **True** if the icon should be shown after the label, otherwise the icon is shown in front of the label.
        color: Color of the badge.
        size: Defines the size of the badge.
        disabled: **True** to show the badge as disabled; also disables its remove button.
        tooltip: Optional tooltip text displayed on hover.
        remove_htmx: Request sent by a remove button next to the label. The button is only shown if this is set.
        remove_label: Accessible name of the remove button, followed by the badge label. Defaults to "Remove".

    """

    __example__ = """
        BadgeConfig(label="New Feature", icon=IconConfig(name="sparkles", size="s"))
    """

    label: str = field(metadata={"doc": _("Badge label.")})
    icon: IconConfig | None = field(default=None, metadata={"doc": _("An optional icon displayed before the text.")})
    icon_end: bool = field(
        default=False,
        metadata={
            "doc": "**True** if the icon should be shown after the label, otherwise the icon is shown in front of the label."
        },
    )
    color: ColorType = field(default="primary", metadata={"doc": _("Color of the badge.")})
    size: Size = field(default="m", metadata={"doc": "Defines the size of the badge."})
    disabled: bool = field(
        default=False,
        metadata={"doc": _("**True** to show the badge as disabled; also disables its remove button.")},
    )
    tooltip: str = field(default="", metadata={"doc": _("Optional tooltip text displayed on hover.")})
    remove_htmx: HtmxConfig | None = field(
        default=None,
        metadata={
            "doc": _("Request sent by a remove button next to the label. The button is only shown if this is set.")
        },
    )
    remove_label: str = field(
        default="",
        metadata={"doc": _('Accessible name of the remove button, followed by the badge label. Defaults to "Remove".')},
    )

    def __post_init__(self) -> None:
        """Validate color, size and the target of the remove request after initialization."""
        validate_nested_configs(self)
        validate_color_type(self.color)
        validate_size(self.size, "size")
        _require_htmx_target(self, "remove_htmx")


def _require_htmx_target(config: object, field_name: str) -> None:
    """Require a target for a button request, because HTMX would otherwise swap the response into the button.

    Args:
        config: The config holding the HtmxConfig.
        field_name: Name of the HtmxConfig field to check.

    Raises:
        ValueError: If the HtmxConfig is set but has no target.

    """
    htmx = getattr(config, field_name)
    if htmx is not None and not htmx.target:
        raise ValueError(  # noqa: TRY003
            f"{config.__class__.__name__}.{field_name} needs a target, e.g. the element that contains the list "
            "and the badges, so the response does not replace the button itself."
        )


@dataclass(kw_only=True)
class BadgeListConfig:
    """Configuration for the badge list component.

    Renders badges as a labelled list, e.g. the active filters above a table. After a badge is removed
    and the list is swapped by HTMX, the focus moves to the next remove button, so keyboard users can
    remove several badges in a row.

    Attributes:
        tag_id: Unique ID of the list, used to restore the focus after an HTMX swap.
        label: Accessible name of the list, e.g. "Active filters".
        items: Badges shown in the list.
        clear_all_htmx: Request sent by a "Remove all" button after the badges. The button is only shown if this is set.
        clear_all_label: Text of the "Remove all" button. Defaults to "Remove all".

    """

    __example__ = """
        BadgeListConfig(
            tag_id="active-filters",
            label="Active filters",
            items=[
                BadgeConfig(
                    label="Country: Germany",
                    remove_htmx=HtmxConfig(request_url="?status=open", target="#results"),
                ),
                BadgeConfig(
                    label="Status: Open",
                    remove_htmx=HtmxConfig(request_url="?country=de", target="#results"),
                ),
            ],
            clear_all_htmx=HtmxConfig(request_url="?", target="#results"),
        )
        """

    tag_id: str = field(metadata={"doc": _("Unique ID of the list, used to restore the focus after an HTMX swap.")})
    label: str = field(metadata={"doc": _('Accessible name of the list, e.g. "Active filters".')})
    items: list[BadgeConfig] = field(default_factory=list, metadata={"doc": _("Badges shown in the list.")})
    clear_all_htmx: HtmxConfig | None = field(
        default=None,
        metadata={
            "doc": _('Request sent by a "Remove all" button after the badges. The button is only shown if this is set.')
        },
    )
    clear_all_label: str = field(
        default="", metadata={"doc": _('Text of the "Remove all" button. Defaults to "Remove all".')}
    )

    def __post_init__(self) -> None:
        """Require an ID and an accessible name, and a target for the remove-all request."""
        validate_nested_configs(self)
        validate_not_empty(self, "tag_id", "label")
        _require_htmx_target(self, "clear_all_htmx")


@dataclass(kw_only=True)
class TextDiffConfig:
    """Configuration for the text_diff component.

    Marks the changes between two texts for readers without a developer background: removed words
    are struck through, added words are underlined, so the meaning does not depend on color.

    Attributes:
        before: Original text.
        after: Changed text.
        show_legend: Show a legend below the text that explains the markings.

    """

    __example__ = """
        TextDiffConfig(before="The meeting is on Monday.", after="The meeting is on Tuesday at noon.")
        """

    before: str = field(metadata={"doc": _("Original text.")})
    after: str = field(metadata={"doc": _("Changed text.")})
    show_legend: bool = field(
        default=True, metadata={"doc": _("Show a legend below the text that explains the markings.")}
    )


@dataclass(kw_only=True)
class CodeDiffConfig:
    """Configuration for the code_diff component.

    Shows the changes between two short code snippets as a unified diff in a code block, with
    syntax highlighting. Needs INSIGHT_UI["load_prism"].

    Attributes:
        before: Original code.
        after: Changed code.
        language: Language for the syntax highlighting, e.g. python.
        filename: Optional file name shown in the toolbar.
        tag_id: Optional ID of the code block.

    """

    __example__ = """
        CodeDiffConfig(
            before='ButtonConfig(label="Save", type="primary")',
            after='ButtonConfig(label="Save", color="primary")',
            language="python",
        )
        """

    before: str = field(metadata={"doc": _("Original code.")})
    after: str = field(metadata={"doc": _("Changed code.")})
    language: str = field(default="text", metadata={"doc": _("Language for the syntax highlighting, e.g. python.")})
    filename: str = field(default="", metadata={"doc": _("Optional file name shown in the toolbar.")})
    tag_id: str = field(default="", metadata={"doc": _("Optional ID of the code block.")})

    def __post_init__(self) -> None:
        """Require a language, because it selects the grammar of the code block."""
        validate_not_empty(self, "language")
