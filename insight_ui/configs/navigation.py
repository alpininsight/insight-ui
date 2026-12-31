# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Configuration classes for navigation components."""

import warnings
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

from insight_ui.configs.base import HtmxConfig, IconConfig
from insight_ui.configs.filter import SearchBarConfig
from insight_ui.configs.input import DropdownConfig
from insight_ui.configs.types import (
    HeadingLevel,
    Size,
    StepStatus,
    validate_heading_level,
    validate_nested_configs,
    validate_not_empty,
    validate_size,
    validate_step_status,
    validate_urls,
)
from insight_ui.configs.utils import BadgeConfig, BrandMarkConfig, LegalNoticeConfig, LogoConfig


@dataclass(kw_only=True)
class NavbarBrandConfig:
    """Configuration for the navbar brand section.

    Describes the brand of the application in the navbar.

    Attributes:
        request_url: URL to navigate to when clicking on the brand.
        mark: Brand mark with logo and wordmark.

    """

    __example__ = """
        NavbarBrandConfig(
            request_url=reverse("index"),
            mark=BrandMarkConfig(
                primary_text="My App",
                logo=LogoConfig(url="img/logo.svg", height="2rem"),
            ),
        )
        """

    request_url: str = field(default="", metadata={"doc": _("URL to navigate to when clicking on the brand.")})
    mark: BrandMarkConfig | None = field(default=None, metadata={"doc": _("Brand mark with logo and wordmark.")})

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow."""
        validate_nested_configs(self)
        validate_urls(self)


@dataclass(kw_only=True)
class NavbarLinkConfig:
    """Configuration for a navbar navigation link.

    Attributes:
        text: Label of the link.
        request_url: The URL to be called when clicking on the link, unless it opens a modal or a dropdown menu.
        icon: An optional icon displayed before the text.
        htmx: Optional HTMX configuration for dynamic content loading.
        need_auth: The link is only displayed for logged-in users.
        staff_only: The link is only displayed for administrators.
        modal_id: ID of a modal dialog to open. The modal must be defined elsewhere in the template.
        dropdown: Configuration of a dropdown menu.
        external: **True** to open the link in a new tab.

    """

    __example__ = """
        NavbarLinkConfig(text="Home", request_url=reverse("index"))
        NavbarLinkConfig(
            text="Docs",
            request_url=reverse("docs"),
            htmx=HtmxConfig(target="#content"),
        )
        NavbarLinkConfig(text="About", modal_id="about-modal")
        """

    text: str = field(metadata={"doc": _("Label of the link.")})
    request_url: str = field(
        default="",
        metadata={
            "doc": _("The URL to be called when clicking on the link, unless it opens a modal or a dropdown menu.")
        },
    )
    icon: IconConfig | None = field(default=None, metadata={"doc": _("An optional icon displayed before the text.")})
    htmx: HtmxConfig | None = field(
        default=None, metadata={"doc": _("Optional HTMX configuration for dynamic content loading.")}
    )
    need_auth: bool = field(default=False, metadata={"doc": _("The link is only displayed for logged-in users.")})
    staff_only: bool = field(default=False, metadata={"doc": _("The link is only displayed for administrators.")})
    modal_id: str = field(
        default="",
        metadata={"doc": _("ID of a modal dialog to open. The modal must be defined elsewhere in the template.")},
    )
    dropdown: DropdownConfig | None = field(default=None, metadata={"doc": _("Configuration of a dropdown menu.")})
    external: bool = field(default=False, metadata={"doc": _("**True** to open the link in a new tab.")})

    def __post_init__(self) -> None:
        """Validate configuration and warn about potential issues.

        Raises:
            ValueError: If a URL uses a scheme that is not allowed or external is set without request_url.

        """
        validate_nested_configs(self)
        validate_urls(self)
        if self.external and not self.request_url:
            msg = f"NavbarLinkConfig '{self.text}': external only applies together with request_url."
            raise ValueError(msg)
        if not self.request_url and not self.modal_id and not self.dropdown:
            warnings.warn(
                f"NavbarLinkConfig '{self.text}' has no request_url, modal_id, or dropdown set. "
                "The link will not be rendered.",
                UserWarning,
                stacklevel=2,
            )
        if self.request_url and self.htmx and self.htmx.request_url:
            warnings.warn(
                f"NavbarLinkConfig '{self.text}' has both 'request_url' and 'htmx.request_url' set. "
                "This may cause conflicting behavior. Use 'request_url' for the href fallback, or "
                "'htmx.request_url' for HTMX requests, but not both.",
                UserWarning,
                stacklevel=2,
            )


@dataclass(kw_only=True)
class UserMenuLinkConfig:
    """Configuration for a user menu link.

    Attributes:
        text: Label of the link.
        request_url: The URL to navigate to when clicking on the link.
        icon: An optional icon displayed before the text.
        staff_only: The link is only displayed for administrators.

    """

    __example__ = """
        UserMenuLinkConfig(text="Profile", request_url=reverse("profile"), icon=IconConfig(name="user", size="s"))
        """

    text: str = field(metadata={"doc": _("Label of the link.")})
    request_url: str = field(metadata={"doc": _("The URL to navigate to when clicking on the link.")})
    icon: IconConfig | None = field(default=None, metadata={"doc": _("An optional icon displayed before the text.")})
    staff_only: bool = field(default=False, metadata={"doc": _("The link is only displayed for administrators.")})

    def __post_init__(self) -> None:
        """Reject empty values for fields that identify or locate the component."""
        validate_nested_configs(self)
        validate_urls(self)
        validate_not_empty(self, "request_url")


@dataclass(kw_only=True)
class UserMenuConfig:
    """Configuration for the user dropdown menu.

    Configures the dropdown menu shown for authenticated users.
    A logout button is always included automatically.

    Attributes:
        links: Additional links to display above the logout button.
        avatar_url: URL to the user's avatar image.
        avatar_alt: Alt text for the avatar image.

    """

    __example__ = """
        UserMenuConfig(
            links=[
                UserMenuLinkConfig(text="Profile", request_url=reverse("profile"), icon=IconConfig(name="user", size="s")),
                UserMenuLinkConfig(text="Settings", request_url=reverse("settings"), icon=IconConfig(name="cog-6-tooth", size="s")),
            ],
            avatar_url=user.profile.avatar_url,
        )
        """

    links: list[UserMenuLinkConfig] = field(
        default_factory=list,
        metadata={"doc": _("Additional links to display above the logout button.")},
    )
    avatar_url: str = field(default="", metadata={"doc": _("URL to the user's avatar image.")})
    avatar_alt: str = field(default="", metadata={"doc": _("Alt text for the avatar image.")})

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow."""
        validate_nested_configs(self)
        validate_urls(self)


@dataclass(kw_only=True)
class LoginScreenConfig:
    """Configuration for the login screen.

    Configures the appearance and available options on the login page.

    Attributes:
        logo: Logo configuration for branding at the top of the login form.
        show_theme_toggle: Show theme toggle button in the corner.
        show_labels: Show labels above input fields instead of just placeholders.
        forgot_password_url: URL for password reset. Empty hides the link.
        alt_login_url: URL for alternative login (e.g., OIDC/SSO). Empty hides the section.
        alt_login_title: Title for the alternative login button.
        sign_up_url: URL for registration. Empty hides the link.

    """

    __example__ = """
        LoginScreenConfig(
            logo=LogoConfig(url="img/logo.svg", height="8rem"),
            show_theme_toggle=True,
            forgot_password_url=reverse("password_reset"),
            alt_login_url=reverse("oidc_login"),
            alt_login_title="Login with SSO",
            sign_up_url=reverse("register"),
        )
        """

    logo: LogoConfig | None = field(
        default=None,
        metadata={"doc": _("Logo configuration for branding at the top of the login form.")},
    )
    show_theme_toggle: bool = field(
        default=True,
        metadata={"doc": _("Show theme toggle button in the corner.")},
    )
    show_labels: bool = field(
        default=False,
        metadata={"doc": _("Show labels above input fields instead of just placeholders.")},
    )
    forgot_password_url: str = field(
        default="",
        metadata={"doc": _("URL for password reset. Empty hides the link.")},
    )
    alt_login_url: str = field(
        default="",
        metadata={"doc": _("URL for alternative login (e.g., OIDC/SSO). Empty hides the section.")},
    )
    alt_login_title: str = field(
        default="",
        metadata={"doc": _("Title for the alternative login button.")},
    )
    sign_up_url: str = field(
        default="",
        metadata={"doc": _("URL for registration. Empty hides the link.")},
    )

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow."""
        validate_nested_configs(self)
        validate_urls(self)


@dataclass(kw_only=True)
class NavbarConfig:
    """Configuration for the navbar component.

    Renders a full navigation bar with brand, links, and optional features.

    The user menu behavior is controlled by LOGIN_URL and the user_menu config:
    - If LOGIN_URL is set and user is not authenticated: show login button (unless hide_login=True)
    - If user is authenticated: show user dropdown with logout (and custom links from user_menu)

    Attributes:
        brand: Describes the brand mark of the application in the navbar.
        links: Contains and describes the navigation items of the navbar.
        search_bar: Configuration for the search bar. If None, no search bar is displayed.
        user_menu: Configuration for the user dropdown menu. None uses defaults (logout only).
        hide_login: If True, hide the login button for unauthenticated users.
        show_language_selector: Displays a dropdown menu for selecting the display language (if defined).
        show_theme_toggle: Displays a button to switch between the light and dark theme of the page.

    """

    __example__ = """
        NavbarConfig(
            brand=NavbarBrandConfig(
                request_url=reverse("index"),
                mark=BrandMarkConfig(
                    primary_text="My App",
                    logo=LogoConfig(url="img/logo.svg", height="2rem"),
                ),
            ),
            links=[
                NavbarLinkConfig(text="Home", request_url=reverse("index")),
                NavbarLinkConfig(text="About", request_url=reverse("about")),
                NavbarLinkConfig(text="Admin", request_url=reverse("admin:index"), staff_only=True),
            ],
            search_bar=SearchBarConfig(
                placeholder="Search...",
                enable_search=True,
            ),
            user_menu=UserMenuConfig(
                links=[
                    UserMenuLinkConfig(text="Profile", request_url=reverse("profile")),
                ],
            ),
            show_theme_toggle=True,
        )
        """

    brand: NavbarBrandConfig | None = field(
        default=None, metadata={"doc": _("Describes the brand mark of the application in the navbar.")}
    )
    links: list[NavbarLinkConfig] = field(
        default_factory=list, metadata={"doc": _("Contains and describes the navigation items of the navbar.")}
    )
    search_bar: SearchBarConfig | None = field(
        default=None,
        metadata={"doc": _("Configuration for the search bar. If None, no search bar is displayed.")},
    )
    user_menu: UserMenuConfig | None = field(
        default=None,
        metadata={"doc": _("Configuration for the user dropdown menu. None uses defaults (logout only).")},
    )
    hide_login: bool = field(
        default=False,
        metadata={"doc": _("If True, hide the login button for unauthenticated users.")},
    )
    show_language_selector: bool = field(
        default=False, metadata={"doc": _("Displays a dropdown menu for selecting the display language (if defined).")}
    )
    show_theme_toggle: bool = field(
        default=False, metadata={"doc": _("Displays a button to switch between the light and dark theme of the page.")}
    )

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class SidebarItemConfig:
    """Configuration for a sidebar navigation item.

    Attributes:
        text: Label of the item.
        request_url: The URL to be called when clicking on the item.
        icon: An optional icon displayed before the text.
        htmx: HTMX configuration for AJAX page changes.
        badge: An optional badge displayed after the text.

    """

    __example__ = """
        SidebarItemConfig(text="Profile", request_url=reverse("profile"))
        """

    text: str = field(metadata={"doc": _("Label of the item.")})
    request_url: str = field(default="", metadata={"doc": _("The URL to be called when clicking on the item.")})
    icon: IconConfig | None = field(default=None, metadata={"doc": _("An optional icon displayed before the text.")})
    htmx: HtmxConfig | None = field(default=None, metadata={"doc": _("HTMX configuration for AJAX page changes.")})
    badge: BadgeConfig | None = field(default=None, metadata={"doc": _("An optional badge displayed after the text.")})

    def __post_init__(self) -> None:
        """Validate configuration and warn about potential issues."""
        validate_nested_configs(self)
        validate_urls(self)
        if not self.request_url:
            warnings.warn(
                f"SidebarItemConfig '{self.text}' has no request_url set. The link will not be rendered.",
                UserWarning,
                stacklevel=2,
            )
        if self.request_url and self.htmx and self.htmx.request_url:
            warnings.warn(
                f"SidebarItemConfig '{self.text}' has both 'request_url' and 'htmx.request_url' set. "
                "This may cause conflicting behavior. Use 'request_url' for the href fallback, or "
                "'htmx.request_url' for HTMX requests, but not both.",
                UserWarning,
                stacklevel=2,
            )


@dataclass(kw_only=True)
class SidebarCategoryConfig:
    """Configuration for a sidebar category (group of items).

    Attributes:
        caption: Category header text.
        icon: Optional category icon.
        items: List of items in this category.

    """

    __example__ = """
        SidebarCategoryConfig(
            caption="Account",
            items=[
                SidebarItemConfig(text="Profile", request_url=reverse("profile")),
                SidebarItemConfig(text="Security", request_url=reverse("security")),
            ],
        )
        """

    caption: str = field(metadata={"doc": _("Category header text.")})
    icon: IconConfig | None = field(default=None, metadata={"doc": _("Optional category icon.")})
    items: list[SidebarItemConfig] = field(default_factory=list, metadata={"doc": _("List of items in this category.")})

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class SidebarDataConfig:
    """Configuration for sidebar content.

    Attributes:
        title: Sidebar title.
        icon: Optional title icon.
        links: Top-level navigation links shown before categories.
        categories_title: Optional heading above the categories section.
        categories: List of navigation categories.

    """

    __example__ = """
        SidebarDataConfig(
            title="Documentation",
            links=[
                SidebarItemConfig(text="Installation", request_url=reverse("install")),
                SidebarItemConfig(text="Getting Started", request_url=reverse("start")),
            ],
            categories_title="Components",
            categories=[
                SidebarCategoryConfig(
                    caption="Account",
                    items=[
                        SidebarItemConfig(text="Profile", request_url=reverse("profile")),
                        SidebarItemConfig(text="Security", request_url=reverse("security")),
                    ],
                ),
            ],
        )
        """

    title: str = field(default="", metadata={"doc": _("Sidebar title.")})
    icon: IconConfig | None = field(default=None, metadata={"doc": _("Optional title icon.")})
    links: list[SidebarItemConfig] = field(
        default_factory=list, metadata={"doc": _("Top-level navigation links shown before categories.")}
    )
    categories_title: str = field(default="", metadata={"doc": _("Optional heading above the categories section.")})
    categories: list[SidebarCategoryConfig] = field(
        default_factory=list, metadata={"doc": _("List of navigation categories.")}
    )

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class SidebarConfig:
    """Configuration for the sidebar layout tag.

    A flexible container for sidebar content that can be positioned on either side,
    with configurable width and mobile behavior.

    Attributes:
        side: Position of the sidebar ("left" or "right"). Auto-detected from block context.
        static: If **True**, the sidebar is sticky; if **False**, it's a drawer (collapsible).
        width: Width of the sidebar ("narrow", "normal", "wide").
        mobile_behavior: Behavior on mobile viewports ("hidden", "drawer").
        sidebar_data: Content for the navigation variant (only used with `sidebar_nav.html`).

    """

    __example__ = """
        {# Basic usage inside sidebar blocks #}
        {% block sidebar_left %}
            {% sidebar %}
                {% include "components/sidebar_nav.html" with sidebar_data=nav_data %}
            {% endsidebar %}
        {% endblock %}

        {# With explicit parameters #}
        {% sidebar side="right" width="wide" mobile_behavior="drawer" %}
            <h2>Table of Contents</h2>
            <nav>...</nav>
        {% endsidebar %}
        """

    side: str = field(
        default="right",
        metadata={"doc": _('Position of the sidebar ("left" or "right"). Auto-detected from block context.')},
    )
    static: bool = field(
        default=True,
        metadata={"doc": _("If **True**, the sidebar is sticky; if **False**, it's a drawer (collapsible).")},
    )
    width: str = field(default="normal", metadata={"doc": _('Width of the sidebar ("narrow", "normal", "wide").')})
    mobile_behavior: str = field(
        default="hidden", metadata={"doc": _('Behavior on mobile viewports ("hidden", "drawer").')}
    )
    sidebar_data: SidebarDataConfig | None = field(
        default=None,
        metadata={"doc": _("Content for the navigation variant (only used with `sidebar_nav.html`).")},
    )

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class FooterDescriptionConfig:
    """Configuration for the footer description section.

    Brief description of the application with optional image.

    Attributes:
        title: Heading of the description.
        text: Brief summary of the application.
        logo: Optional image displayed below the description text.

    """

    __example__ = """
        FooterDescriptionConfig(
            title="My App",
            text="A modern web application.",
        )
        """

    title: str = field(default="", metadata={"doc": _("Heading of the description.")})
    text: str = field(default="", metadata={"doc": _("Brief summary of the application.")})
    logo: LogoConfig | None = field(
        default=None, metadata={"doc": _("Optional image displayed below the description text.")}
    )

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class FooterContactConfig:
    """Configuration for footer contact information.

    Contact information, link to the imprint, privacy policy and a contact email address.

    Attributes:
        email: Contact email address; the link adds mailto:.
        imprint_url: Link to an imprint.
        privacy_url: Link to a privacy policy.

    """

    __example__ = """
        FooterContactConfig(
            email="support@example.com",
            imprint_url="/imprint/",
            privacy_url="/privacy/",
        )
        """

    email: str = field(default="", metadata={"doc": _("Contact email address; the link adds mailto:.")})
    imprint_url: str = field(default="", metadata={"doc": _("Link to an imprint.")})
    privacy_url: str = field(default="", metadata={"doc": _("Link to a privacy policy.")})

    def __post_init__(self) -> None:
        """Reject URL schemes the fields do not allow and an email that is not an address.

        Raises:
            ValueError: If a URL uses a scheme that is not allowed or email starts with mailto: or is no address.

        """
        validate_urls(self)
        if not self.email:
            return
        if self.email.lower().startswith("mailto:"):
            msg = "FooterContactConfig.email: pass the address without mailto:, the link adds it."
            raise ValueError(msg)
        try:
            validate_email(self.email)
        except ValidationError as error:
            msg = f"FooterContactConfig.email: {self.email!r} is not an email address."
            raise ValueError(msg) from error


@dataclass(kw_only=True)
class FooterConfig:
    """Configuration for the footer component.

    Renders a complete page footer.

    Attributes:
        description: Brief description of the application with optional image.
        links: List of the main navigation items of the application.
        contact: Contact information, link to the imprint, privacy policy and a contact email address.
        legal: Legal notice with copyright, license, and version information.
        version: Information about the current version.

    """

    __example__ = """
        FooterConfig(
            description=FooterDescriptionConfig(
                title="My App",
                text="A modern web application.",
            ),
            links=[
                NavbarLinkConfig(text="Home", request_url=reverse("index")),
                NavbarLinkConfig(text="Docs", request_url="https://docs.example.com"),
            ],
            contact=FooterContactConfig(
                email="support@example.com",
                imprint_url="/imprint/",
                privacy_url="/privacy/",
            ),
            legal=LegalNoticeConfig(
                year=2026,
                holder="My Company",
            ),
            version="v1.0.0",
        )
        """

    description: FooterDescriptionConfig | None = field(
        default=None, metadata={"doc": _("Brief description of the application with optional image.")}
    )
    links: list[NavbarLinkConfig] = field(
        default_factory=list, metadata={"doc": _("List of the main navigation items of the application.")}
    )
    contact: FooterContactConfig | None = field(
        default=None,
        metadata={"doc": _("Contact information, link to the imprint, privacy policy and a contact email address.")},
    )
    legal: LegalNoticeConfig | None = field(
        default=None,
        metadata={"doc": _("Legal notice with copyright, license, and version information.")},
    )
    version: str = field(default="", metadata={"doc": _("Information about the current version.")})

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class BreadcrumbItemConfig:
    """Configuration for a breadcrumb navigation item.

    Attributes:
        text: Label of the link.
        request_url: The URL to be called when clicking on the link.
        icon: Optional icon (typically for home item).

    """

    __example__ = """
        BreadcrumbItemConfig(text="Home", request_url="/", icon=IconConfig(name="home"))
        """

    text: str = field(metadata={"doc": _("Label of the link.")})
    request_url: str = field(default="", metadata={"doc": _("The URL to be called when clicking on the link.")})
    icon: IconConfig | None = field(default=None, metadata={"doc": _("Optional icon (typically for home item).")})

    def __post_init__(self) -> None:
        """Require a label and reject URL schemes the fields do not allow."""
        validate_nested_configs(self)
        if not isinstance(self.text, Promise):
            validate_not_empty(self, "text")
        validate_urls(self)


@dataclass(kw_only=True)
class BreadcrumbsConfig:
    """Configuration for the breadcrumbs component.

    Renders a breadcrumb navigation trail.

    Attributes:
        items: List of breadcrumb navigation items.
        htmx: Optional HTMX configuration for AJAX navigation.

    """

    __example__ = """
        BreadcrumbsConfig(
            items=[
                BreadcrumbItemConfig(text="Home", request_url="/", icon=IconConfig(name="home")),
                BreadcrumbItemConfig(text="Products", request_url="/products/"),
                BreadcrumbItemConfig(text="Laptops"),
            ],
        )
        """

    items: list[BreadcrumbItemConfig] = field(
        default_factory=list, metadata={"doc": _("List of breadcrumb navigation items.")}
    )
    htmx: HtmxConfig | None = field(
        default=None, metadata={"doc": _("Optional HTMX configuration for AJAX navigation.")}
    )

    def __post_init__(self) -> None:
        """Require a URL on every item before the last one; the last item is the current page."""
        validate_nested_configs(self)
        self.validate_items()

    def validate_items(self, *, resolve_lazy: bool = False) -> None:
        """Keep lazy labels and URLs unresolved during setup, and validate them before rendering.

        Args:
            resolve_lazy: Whether to check lazy labels and URLs too; the tag sets it before rendering.

        Raises:
            ValueError: If an item has no text or an item before the last one has no request_url.

        """
        for item in self.items:
            if resolve_lazy or not isinstance(item.text, Promise):
                validate_not_empty(item, "text")
        for item in self.items[:-1]:
            if not resolve_lazy and isinstance(item.request_url, Promise):
                continue
            if not item.request_url:
                msg = f"BreadcrumbsConfig item {item.text!r} needs a request_url; only the last item may omit it."
                raise ValueError(msg)


@dataclass(kw_only=True)
class StepperItemConfig:
    """Configuration for a step in the stepper component.

    Attributes:
        title: Title of the step.
        description: Additional description of the step below the title.
        request_url: URL called when the user clicks on the title of the step.
        status: Status of the step.

    """

    __example__ = """
        StepperItemConfig(title="Address", description="Enter shipping address", status="completed")
        """

    title: str = field(metadata={"doc": _("Title of the step.")})
    description: str = field(default="", metadata={"doc": _("Additional description of the step below the title.")})
    request_url: str = field(
        default="", metadata={"doc": _("URL called when the user clicks on the title of the step.")}
    )
    status: StepStatus = field(default="pending", metadata={"doc": _("Status of the step.")})

    def __post_init__(self) -> None:
        """Validate status after initialization."""
        validate_urls(self)
        validate_step_status(self.status)


@dataclass(kw_only=True)
class StepperConfig:
    """Configuration for the stepper component.

    Renders a graphical representation of process steps.

    Attributes:
        items: List of step configurations.

    """

    __example__ = """
        StepperConfig(
            items=[
                StepperItemConfig(title="Address", description="Enter shipping address", status="completed"),
                StepperItemConfig(title="Payment", description="Select payment method", status="current"),
                StepperItemConfig(title="Review", description="Review and confirm"),
            ],
        )
        """

    items: list[StepperItemConfig] = field(default_factory=list, metadata={"doc": _("List of step configurations.")})

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class MinimalStepperConfig:
    """Configuration for the minimal_stepper component.

    Renders a compact progress indicator.

    Attributes:
        steps: Status of each process step.
        step_count: Number of process steps. (Only if 'steps' is not set!)
        current_step: Current step of the process. (Only if 'steps' is not set!)
        current_step_status: Status of the current step. (Only if 'steps' is not set!)
        icon_size: Size of the step icons.

    """

    __example__ = """
        MinimalStepperConfig(step_count=5, current_step=3)
        """

    steps: list[StepStatus] = field(default_factory=list, metadata={"doc": _("Status of each process step.")})
    step_count: int = field(default=0, metadata={"doc": _("Number of process steps. (Only if 'steps' is not set!)")})
    current_step: int = field(
        default=0, metadata={"doc": _("Current step of the process. (Only if 'steps' is not set!)")}
    )
    current_step_status: StepStatus = field(
        default="current", metadata={"doc": _("Status of the current step. (Only if 'steps' is not set!)")}
    )
    icon_size: Size = field(default="xs", metadata={"doc": _("Size of the step icons.")})

    def __post_init__(self) -> None:
        """Validate icon_size and step status values after initialization."""
        validate_size(self.icon_size, "icon_size")
        validate_step_status(self.current_step_status, "current_step_status")
        for i, status in enumerate(self.steps):
            validate_step_status(status, f"steps[{i}]")


@dataclass(kw_only=True)
class BulletPointItemConfig:
    """Configuration for an item in the bullet_point_list component.

    Attributes:
        title: Title of the item.
        description: Additional description of the item below the title.
        request_url: URL called when the user clicks on the item.
        status: Status of the item.

    """

    __example__ = """
        BulletPointItemConfig(title="Setup", description="Initial configuration", status="completed")
        """

    title: str = field(metadata={"doc": _("Title of the item.")})
    description: str = field(default="", metadata={"doc": _("Additional description of the item below the title.")})
    request_url: str = field(default="", metadata={"doc": _("URL called when the user clicks on the item.")})
    status: StepStatus = field(default="pending", metadata={"doc": _("Status of the item.")})

    def __post_init__(self) -> None:
        """Validate status after initialization."""
        validate_urls(self)
        validate_step_status(self.status)


@dataclass(kw_only=True)
class BulletPointListConfig:
    """Configuration for the bullet_point_list component.

    Renders a graphical representation of a bullet point list.

    Attributes:
        items: List of bullet point items.
        htmx: Optional HTMX configuration for AJAX navigation.

    """

    __example__ = """
        BulletPointListConfig(
            items=[
                BulletPointItemConfig(title="Setup", description="Initial configuration", status="completed"),
                BulletPointItemConfig(title="Configure", description="Add settings", status="current"),
                BulletPointItemConfig(title="Deploy", description="Push to production"),
            ],
        )
        """

    items: list[BulletPointItemConfig] = field(default_factory=list, metadata={"doc": _("List of bullet point items.")})
    htmx: HtmxConfig | None = field(
        default=None, metadata={"doc": _("Optional HTMX configuration for AJAX navigation.")}
    )

    def __post_init__(self) -> None:
        """Require config instances in the fields that hold other configs."""
        validate_nested_configs(self)


@dataclass(kw_only=True)
class AccordionItemConfig:
    """Configuration for an accordion section.

    Attributes:
        title: Section title.
        content: Section content.
        open: Whether section is initially open.

    """

    __example__ = """
        AccordionItemConfig(title="What is Django?", content="Django is...")
        """

    title: str = field(metadata={"doc": _("Section title.")})
    content: str = field(metadata={"doc": _("Section content.")})
    open: bool = field(default=False, metadata={"doc": _("Whether section is initially open.")})


@dataclass(kw_only=True)
class AccordionConfig:
    """Configuration for the accordion component.

    Renders expandable/collapsible sections.

    Attributes:
        tag_id: Unique tag ID for identifying the element in JavaScript.
        items: List of individual sections.
        exclusive: If **True** only one section can be open at a time.
        heading_level: Heading level of the section titles.

    """

    __example__ = """
        AccordionConfig(
            tag_id="faq-accordion",
            items=[
                AccordionItemConfig(title="What is Django?", content="Django is..."),
                AccordionItemConfig(title="What is HTMX?", content="HTMX is..."),
            ],
            exclusive=True,
        )
        """

    tag_id: str = field(metadata={"doc": _("Unique tag ID for identifying the element in JavaScript.")})
    items: list[AccordionItemConfig] = field(default_factory=list, metadata={"doc": _("List of individual sections.")})
    exclusive: bool = field(default=True, metadata={"doc": _("If **True** only one section can be open at a time.")})
    heading_level: HeadingLevel = field(default=3, metadata={"doc": _("Heading level of the section titles.")})

    def __post_init__(self) -> None:
        """Reject an empty tag_id and validate heading_level."""
        validate_nested_configs(self)
        validate_not_empty(self, "tag_id")
        validate_heading_level(self.heading_level)


@dataclass(kw_only=True)
class TabConfig:
    """Configuration for a single tab.

    Attributes:
        tag_id: Unique tag ID for identifying the element in JavaScript.
        title: Label of the tab button.
        request_url: The URL to be called when the tab is clicked.
        active: Whether this tab is initially active.

    """

    __example__ = """
        TabConfig(tag_id="general", title="General", request_url=reverse("conf_general"), active=True)
        """

    tag_id: str = field(metadata={"doc": _("Unique tag ID for identifying the element in JavaScript.")})
    title: str = field(metadata={"doc": _("Label of the tab button.")})
    request_url: str = field(metadata={"doc": _("The URL to be called when the tab is clicked.")})
    active: bool = field(default=False, metadata={"doc": _("Whether this tab is initially active.")})

    def __post_init__(self) -> None:
        """Reject empty values for fields that identify or locate the component."""
        validate_urls(self)
        validate_not_empty(self, "tag_id", "request_url")


@dataclass(kw_only=True)
class TabsConfig:
    """Configuration for the tabs component.

    Renders a tabbed interface with HTMX content loading.

    Attributes:
        tag_id: Unique tag ID for identifying the element in JavaScript.
        tabs: List of tab buttons.
        label: Non-visible additional title that is to be read aloud by screen readers.
        htmx: Shared request options such as push_url or a loading indicator.

    """

    __example__ = """
        TabsConfig(
            tag_id="settings-tabs",
            label="Settings",
            tabs=[
                TabConfig(tag_id="general", title="General", request_url=reverse("conf_general"), active=True),
                TabConfig(tag_id="security", title="Security", request_url=reverse("conf_security")),
                TabConfig(tag_id="notifications", title="Notifications", request_url=reverse("conf_notifications")),
            ],
        )
        """

    tag_id: str = field(metadata={"doc": _("Unique tag ID for identifying the element in JavaScript.")})
    tabs: list[TabConfig] = field(metadata={"doc": _("List of tab buttons.")})
    label: str = field(
        default="", metadata={"doc": _("Non-visible additional title that is to be read aloud by screen readers.")}
    )
    htmx: HtmxConfig | None = field(
        default=None, metadata={"doc": _("Shared request options such as push_url or a loading indicator.")}
    )

    def __post_init__(self) -> None:
        """Require at least one tab and set the first tab as active if no tab is currently active.

        Raises:
            ValueError: If tabs is empty.

        """
        validate_nested_configs(self)
        if not self.tabs:
            raise ValueError(f"TabsConfig {self.tag_id} needs at least one tab.")  # noqa: TRY003
        if any(tab.active for tab in self.tabs):
            return

        self.tabs[0].active = True
