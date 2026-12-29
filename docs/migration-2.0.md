<!--
SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
SPDX-License-Identifier: AGPL-3.0-only
-->

# Migrating to Insight UI 2.0

This guide covers consumer changes on `develop` since the `v1.15.1` tag.
There is no `2.0.0` tag yet. The runtime Python and Django requirements are
unchanged. The dev pin `django-stubs` moved from 6.1.1 to 6.1.2. The carousel
refactors replace the old card, image and 3D carousel templates, along with
the 3D carousel browser module. See the carousel sections below for their
replacements.

Apply the checklist, then read the section for each hit. Every break below
has a before/after snippet, the pull request that introduced it, and a search
pattern for a host project.

[Getting started](getting-started.md) | [Design system](design-system.md) | [Guide index](README.md)

## Checklist

- [ ] Rename the six color-family tokens in two passes. Do this before any other class edit.
- [ ] Replace the family `-hover` / `-active` tokens with `-action-hover` / `-action-active`, and use `-text` for colored text.
- [ ] Replace `#loading-indicator` and stop relying on an `hx-indicator` inherited from `<body>`.
- [ ] Check first paint when the visitor has not saved a theme, including a dark operating system.
- [ ] When extending the package base, remove outer wrappers that duplicate its page padding or max-width; keep wrappers that arrange content within a page. Review `{% page padding %}`, which is vertical only now.
- [ ] Drop host offsets for the fixed navbar (`pt-16`, `top-16`); set `--insight-navbar-height` for a taller navbar.
- [ ] Wait for tooltips in browser tests, or set `INSIGHT_UI["tooltip_show_delay"]` to `0`.
- [ ] Point form error targets at `#<tag_id>-error` when the form has a `tag_id`.
- [ ] Update selectors and DOM tests for footer headings, icon wrappers, tooltip wrappers, the required asterisk and the removed `#<side>-sidebar-mobile` copy. When extending `base.html`, remove a duplicate skip link to its main content; retain links to other host destinations.
- [ ] Expect `aria-disabled="true"` instead of `disabled` on disabled buttons and links, with no `href`, `onclick` or `hx-*`; re-render with `disabled=False` to restore the configured actions.
- [ ] Update selectors for toggle and radio block labels (`.choice`, neutral by default; `variant="outline"` is closest to the old look) and the switch track (`.switch-track`).
- [ ] Keep `{% surface %}` hrefs relative or `http` / `https` / `mailto` / `tel`, and pass layout-tag attributes unescaped.
- [ ] Let layout-tag filters and `_()` translations resolve on each render. A filter on a quoted value is kept.
- [ ] Give `{% tabs %}` a stable `id`. Expect one active tab, `type="button"`, an SVG for `icon`, and `hx-trigger="load, click"` on the active HTMX tab.
- [ ] In a right-to-left container, ArrowLeft moves to the next tab.
- [ ] Build configs with keyword arguments only; positional calls raise `TypeError`.
- [ ] Pass config dataclasses into template tags. Dictionaries are rejected.
- [ ] Build nested configs as dataclasses too (`items`, `icon`, `htmx`, `image`, `actions`); dicts there raise `TypeError`.
- [ ] Build `geo_map` datasets and markers as `GeoMapDatasetConfig` and `GeoMapMarkerConfig`; dicts raise `TypeError`.
- [ ] Rename alert `type`, infobox `info_type` and status screen `status` to `severity`.
- [ ] Drop `foreground_color=` and `aria_label=` on `corner_ribbon`; the text follows the fill color and is the link name.
- [ ] Drop `aria_label=` on `NavbarBrandConfig`; the brand link is named by its wordmark.
- [ ] Map stepper booleans and the old step strings onto `pending` / `current` / `completed` / `failed`.
- [ ] Replace `completed=` / `current=` on bullet point items with `status=`, and pass `request_url` as a URL, not a URL name.
- [ ] Replace the `diff` filter with `{% text_diff %}` or `{% code_diff %}` and drop `|safe`.
- [ ] Pass HTML for card, article, live content, websocket and table cell content as `mark_safe()` or `format_html()`; plain strings are escaped.
- [ ] Replace `FormFieldConfig` with the concrete field config. Pass `name=` as a keyword.
- [ ] Give every button a non-empty label, and give ids, names and URLs that the configs now require.
- [ ] Give every breadcrumb item except the last a `request_url`, and select breadcrumbs as `nav ol`.
- [ ] Use relative URLs or the allowed schemes in config URL fields (links: `http`, `https`, `mailto`, `tel`; images also `data`), and rename `mail_url=` / `imprint=` / `privacy=` on `FooterContactConfig` to `email=` / `imprint_url=` / `privacy_url=`.
- [ ] Use lowercase hyphenated `DataAttrConfig` names.
- [ ] Write links in infobox messages and page header descriptions as Markdown, or pass HTML there as `mark_safe()`; `|markdownify` shows HTML tags from plain strings as text.
- [ ] Remove `trigger=` from `HtmxConfig`.
- [ ] Rename `htmx_config=` to `htmx=` on buttons, forms, the search bar and `generic_filter`.
- [ ] Rename `badge_config=` (hero), `table_config=` and `view_radio_config=` (toggle view), `usermenu=` (navbar) and `empty_msg=` (table).
- [ ] Re-check `swap_method` on navbar, footer, sidebar, search, generic filter, form and bullet lists.
- [ ] Re-check `push_url=False` on dropdown items, the navbar user menu and the search bar.
- [ ] Rebuild query builder views on `parse_filters` and `build_query`, and rename `model_fields` to `fields`.
- [ ] Move `show_global_loading_indicator=` from `live_content` into its `HtmxConfig`, and give a second `chat` on a page its own `tag_id`.
- [ ] Rebuild infinite scroll views on `current_page` and answer further pages with `{% infinite_scroll_items %}`.
- [ ] Replace `hx_target_id=` / `hx_swap_method=` on `radio_block` with `htmx=HtmxConfig(target="#…", swap_method="outerHTML")`.
- [ ] Replace `explanation=` with `help_text=`, and expect `disabled_reason` as visible text below form fields.
- [ ] Give form fields that share a `name` on one page their own `tag_id`; fields without one take their id from `name`.
- [ ] Replace button and badge `type=` / `outline=` / `subtle=` with `color=` and `variant=`, and the old `btn-*` color classes with `btn` plus modifiers.
- [ ] Replace `get_page` with Django's `Paginator`, drop `surrounding_pages`, rename `ipp_config=` to `items_per_page=`, and pass an `HtmxConfig` where pagination should swap via HTMX.
- [ ] Replace `image_carousel` and `CardCarouselConfig` / `ImageCarouselConfig` with `{% carousel %}` and `CarouselConfig`; rename `carousel_items=` to `items=` and image `description=` to `caption=`, and stop rendering or styling `.carousel-dot` yourself.
- [ ] Rename `cards=` to `items=` on `toggle_view`, the view value `"card"` to `"grid"`, drop `current_view=`, and always pass a `view_switch`.
- [ ] Rename `three_d_carousel` / `ThreeDCarouselConfig` to `ring_carousel` / `RingCarouselConfig`, pass `items=` (and `item_template=` for own content) instead of `carousel_items=`, rename `velocity=` to `duration=`, and drop the fixed-height wrapper.

## Color tokens are a silent break

[#693](https://github.com/alpininsight/insight-ui/pull/693) renamed the six families
`primary`, `secondary`, `success`, `warning`, `danger` and `info`.
The old names still match a real token, and the meaning has changed.

| v1.15.1 | Meaning then | 2.0 name |
| --- | --- | --- |
| `--color-insight-<family>-text` | White text on a filled button | `--color-insight-<family>-on-action` |
| `--color-insight-<family>-foreground` | Colored text and icons | `--color-insight-<family>-text` |
| `--color-insight-<family>-foreground-dark` | Same color in the dark theme | `--color-insight-<family>-text-dark` |

Utility classes follow the variable name. `text-insight-danger-foreground`
becomes `text-insight-danger-text`. The same substring is in `bg-`, `border-`
and other utilities generated from that token.

A host rule that still says `text-insight-primary-text` compiles. In v1.15.1
that class was white text on a filled button. It is now the colored text tone
(`#0856C0` in the light theme).

Do the replacement in this order. Pass 2 writes the new `-text` names. Running
it first makes a later `-text` → `-on-action` pass rewrite those names as well.

```bash
# 1. Old on-action token. The (?!-) skip keeps a later -text-dark result intact.
perl -pi -e 's/insight-(primary|secondary|success|warning|danger|info)-text(?!-)/insight-$1-on-action/g' FILES

# 2. Old colored-text token, including the -dark variant.
perl -pi -e 's/insight-(primary|secondary|success|warning|danger|info)-foreground/insight-$1-text/g' FILES
```

Limit both passes to those six families. A global `-text` → `-on-action` replace
also rewrites `--color-insight-text-body`, `--color-insight-text-headline`,
`--color-insight-text-muted` and `--color-insight-text-link`. Those names did
not change. The old value was `#FFFFFF` in both themes; 2.0 keeps it for
`-on-action` and the new `-on-action-dark`, which a theme can set for a dark
theme fill that needs other text.

Before:

```html
<button class="bg-insight-danger-action text-insight-danger-text">Delete</button>
<p class="text-insight-danger-foreground">Something failed.</p>
```

After:

```html
<button class="bg-insight-danger-action text-insight-danger-on-action">Delete</button>
<p class="text-insight-danger-text">Something failed.</p>
```

Search:

```text
insight-(primary|secondary|success|warning|danger|info)-(text|foreground)
```

Review matches of `-text` before editing. A match that is already the colored
text tone on a migrated tree must stay `-text`.

### Readable text colors and fewer state tokens

The six color families keep these tokens: the accent (`primary`), `-text`,
`-action` with `-action-hover` and `-action-active`, `-on-action` and `-soft`.
The table in [the design system guide](design-system.md#color-families) says
which one to use for what.

| v1.15.1 | 2.0 |
| --- | --- |
| `--color-insight-<family>-hover`, `-active` and their `-dark` variants | Removed. Fills use `-action-hover` / `-action-active`; text uses `-text`. |
| `--color-insight-text-link` without a dark value | `--color-insight-text-link-dark` (`#72AEFF`) |
| `--color-insight-text-link-hover` `#72AEFF` in both themes | `#1555B0` in the light theme, `--color-insight-text-link-hover-dark` `#90C5FF` |
| `{% icon color="primary" %}` renders `text-insight-primary` | Renders `text-insight-primary-text`, readable in the dark theme |

The family accent (`text-insight-danger`) does not change with the theme, and
as text it lacks contrast in one of them. The package templates now use the
`-text` token for text and icons, so colored text and icons get lighter in the
dark theme: the info box title, form and login errors, the logout entry, the
footer mail link, hover colors of collapsible and table headers, sidebar
category headings and the current table of contents entry. Tabs keep the
`-text` color after switching; before, the tab that was active on page load
kept its primary classes.

Before:

```css
@theme {
    --color-insight-primary-hover: #4F46E5;
    --color-insight-primary-active: #4338CA;
}
```

```html
<p class="text-insight-danger">Something failed.</p>
```

After, set the states of filled controls and use the text token:

```css
@theme {
    --color-insight-primary-action-hover: #4F46E5;
    --color-insight-primary-action-active: #4338CA;
}
```

```html
<p class="text-insight-danger-text">Something failed.</p>
```

Search: `-hover:` and `-active:` after a family name in theme files,
`text-insight-<family>-hover`, and `text-insight-<family>` followed by a space
or quote in templates. The [token check](../scripts/check_design_tokens.py)
reports the last one.

## Page shell

### Global loading bar

[#723](https://github.com/alpininsight/insight-ui/pull/723) and
[#718](https://github.com/alpininsight/insight-ui/pull/718).

The bar's id is `insight-global-loading-indicator`. It is `aria-hidden="true"`.
A separate `#insight-global-loading-status` live region announces a request
that is still running after one second. The old `role="progressbar"` is gone.

Before:

```html
<div hx-indicator="#loading-indicator"></div>
```

After:

```html
<div hx-indicator="#insight-global-loading-indicator"></div>
```

Search: `#loading-indicator` and `role="progressbar"` on the old bar.
`insight-global-loading-indicator` does not contain the `#loading-indicator` string.

### The body no longer sets an indicator

[#718](https://github.com/alpininsight/insight-ui/pull/718).

`<body>` used to carry `hx-indicator="#loading-indicator"`. Child requests
inherited it. The bar is now shown from `htmx:beforeSend` and hidden from
`htmx:afterRequest`. A request inside
`[data-insight-global-indicator="false"]` is ignored.

Before:

```html
<body hx-indicator="#loading-indicator">
```

After, a host element that relied on that inheritance sets its own indicator:

```html
<form hx-post="/save/" hx-indicator="#insight-global-loading-indicator"></form>
```

Background polling opts out with
`data-insight-global-indicator="false"` or
`HtmxConfig(show_global_loading_indicator=False)`.
`LiveContentConfig.show_global_loading_indicator` defaults to `False`, so live
content polling does not show the bar.

Search: `hx-indicator` on elements that have no indicator of their own, and
`show_global_loading_indicator`.

### Spacing and content width

All parts of the page now share one distance to the window edge,
`--insight-gutter` (1rem on phones, growing to 2rem from about 64rem). In
v1.15.1 each part had its own: navbar `px-4`, footer and sidebars `px-4` /
`md:px-6`, page header `px-4` / `md:px-16` with a `max-w-4xl` column, and the
content none at all.

The content is limited to a centered box of `--insight-content-max-width`
(default `80rem`). `#content` is a three-column grid: its direct children sit
in the content column, and `{% page %}` bands span the whole content area
(up to the sidebars) while their text stays in the column. Add the class
`insight-full-bleed` to your own direct children for the same effect.

| Setting or context | Effect |
| --- | --- |
| `INSIGHT_UI["content_max_width"]` | Content width for all pages, e.g. `"64rem"` |
| `content_max_width` (template context) | Content width for one page |
| `content_full_width=True` (template context) | No box and no grid; the page manages its own width |
| `INSIGHT_UI["align_navbar_footer_to_content"]` | Navbar and footer put their content into the content box instead of spanning the window |
| `content_fill=True` (template context) | Unchanged flex column for filling pages such as a login, now boxed |

`{% page padding=... %}` pads only vertically; the box provides the horizontal
gutter. The page header's text now uses the content width instead of
`max-w-4xl`.

Before:

```text
{% block content %}
    <div class="px-4 mx-auto max-w-7xl">{% page padding="m" %}...{% endpage %}</div>
{% endblock %}
```

After, drop the wrapper; the base template boxes the content:

```text
{% block content %}
    {% page padding="m" %}...{% endpage %}
{% endblock %}
```

Because direct children of `#content` are grid items, `float` has no effect on
them and their vertical margins add up instead of collapsing (`mb-4` followed
by `mt-8` is now 48px, not 32px). Elements one level deeper behave as before.
A `{% page %}` nested in another container stays in the content column.

Search: host base templates and pages for `px-`, `max-w-` and `mx-auto`
wrappers around the content, `{% page padding=`, and floated or margin-spaced
top-level elements.

### Fixed navbar is sticky

With `INSIGHT_UI["navbar_fixed"]`, v1.15.1 positioned the navbar with
`position: fixed` and reserved its height with `pt-16` on `#main`. The header
is now `position: sticky` and stays in the page flow, so `#main` no longer has
`pt-16`. On screen it behaves the same: the navbar stays at the top while the
page scrolls.

The navbar height is one variable, `--insight-navbar-height` (default `4rem`).
Sticky sidebars, the drawer button and the scroll padding for anchor targets
start below it. A host with a taller navbar sets the variable
once instead of overriding `top-16`, `pt-16` and `calc(100dvh - 4rem)`.

```css
:root {
    --insight-navbar-height: 5rem;
}
```

Search: host CSS or templates that compensate the fixed navbar with `pt-16`,
`mt-16` or `top-16`, and scripts that expect the navbar to be
`position: fixed`.

### Theme before first paint

[#707](https://github.com/alpininsight/insight-ui/pull/707).

The inline script in `base.html` runs before stylesheets. A saved
`localStorage` value of `light` or `dark` wins. With no saved choice the
script follows `prefers-color-scheme`. It also toggles the `dark` class on
`<html>`. v1.15.1 always started on `light` and did not set that class in this
script.

Before:

```javascript
const theme = localStorage.getItem("insight-ui-theme") || "light";
document.documentElement.setAttribute("data-theme", theme);
```

After:

```javascript
const saved = localStorage.getItem("insight-ui-theme");
const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
const theme = (saved === "dark" || saved === "light") ? saved : (prefersDark ? "dark" : "light");
document.documentElement.setAttribute("data-theme", theme);
document.documentElement.classList.toggle("dark", theme === "dark");
```

To force the old first paint, set `localStorage['insight-ui-theme'] = 'light'`
before the page loads. Search screenshots and login pages for a dark OS theme.
The storage key is still `insight-ui-theme`.

### Tooltip delay

[#712](https://github.com/alpininsight/insight-ui/pull/712).

`<html>` sets `data-tooltip-delay` from `INSIGHT_UI["tooltip_show_delay"]`,
default `400`. Hover waits. Keyboard focus still opens the tooltip immediately.

Before, a hover test could read the tooltip on the next frame. After, wait
400 ms, or set the delay to `0` in the test settings:

```python
INSIGHT_UI = {"tooltip_show_delay": 0}
```

Search: `data-insight-tooltip` in browser tests that hover and assert at once.

## Layout tags

[#748](https://github.com/alpininsight/insight-ui/pull/748).

`section`, `page`, `hbox`, `vbox`, `grid`, `surface`, `list` and `listitem` escape
`id`, `class`, `style`, `aria-label`, `aria-labelledby` and `href` when they
write those attributes. Pass the raw value. An already escaped string is
escaped again.

`{% surface href=... %}` allows a relative URL (no scheme, including
`//host`, `?query` and `#fragment`) and the schemes `http`, `https`,
`mailto` and `tel`. Any other scheme raises `ValueError` while rendering. `javascript:`
and `data:` are rejected. `ImageConfig.url` still accepts a `data:` URL. That
allowlist is only the surface href.

Before:

```text
{% load layout_tags %}
{% surface href=report_url %}Report{% endsurface %}
```

```python
report_url = "javascript:alert(1)"
```

After, use a relative path or an `http`, `https` or `mailto` URL:

```python
report_url = "/reports/1/"
```

Search: `{% surface` together with `href=`, and layout-tag attributes that are
passed through `|escape` or `mark_safe`.

[#735](https://github.com/alpininsight/insight-ui/pull/735) resolves every
layout-tag argument when the template renders. That includes filters and
`_()` translations. A quoted literal used to be fixed while the template was
parsed, and a filter on that literal was dropped. The same compiled template
can now render in the language of each request.

`{% surface href %}` runs those filters first, then applies the scheme
allowlist above. A filtered value such as `"java"|add:"script:alert(1)"`
raises `ValueError`. [#748](https://github.com/alpininsight/insight-ui/pull/748)
added the escaping and the allowlist. It did not resolve arguments per render.

Before, this filter was dropped and the id stayed `tab-`:

```text
{% load layout_tags %}
{% section id="tab-"|add:name %}...{% endsection %}
```

After, with `name` equal to `intro`, the id is `tab-intro`.

Search: `{% section`, `{% surface`, `{% hbox`, `{% tabs` and `{% tab` with a
`|` filter on a quoted argument, and `_("` inside those tags.

`{% surface radius=… %}` uses the radius token of the same name
(`rounded-insight-m` for `"m"`), so a theme can change it. The old classes were
one Tailwind step larger: `"m"` was 8px and is 6px now, `"xl"` was 16px and is
12px. `radius="none"` now squares the corners; before, it kept the variant's
rounding. Search: `{% surface` with `radius=`.

`{% modal %}` accepts `config=ModalConfig(...)`. A single `id`, `title`,
`width` or `show_close` argument overrides the config.
`ModalConfig.id` must be non-empty ([#719](https://github.com/alpininsight/insight-ui/pull/719)).
The modal shell adds the blocks `modal_body` and `modal_footer`. The blocks
already on `base.html` are unchanged.

## Tabs

[#735](https://github.com/alpininsight/insight-ui/pull/735).

`id` and `label` on `{% tabs %}` name the group. `id` is the
`data-insight-tabs` value and the prefix of each panel id. `label` is the
tablist `aria-label`, and the attribute is omitted when `label` is empty.
In v1.15.1 those arguments were parsed and then ignored, so the group id
changed on every render and the tablist label was empty.

The same two arguments override a `TabsConfig`: `id` replaces `tag_id`.
`config` has to be a `TabsConfig`. A dict raises `TypeError`. An empty
`tabs` list raises `ValueError` (`needs at least one tab`) as soon as the
config is built. `{% tabs config=... %}` together with `{% tab %}` blocks
raises `ValueError`. `{% tab %}` outside `{% tabs %}` raises
`TemplateSyntaxError`.

Unknown arguments raise `ValueError` (`Unknown parameter 'colour'`).
`{% tabs %}` accepts `id`, `label` and `config`. `{% tab %}` accepts `id`,
`label`, `active`, `request_url` and `icon`.

A `{% tab %}` may sit inside `{% if %}` or `{% for %}`, and its arguments
may be variables. Exactly one tab is active, chosen again on every render:
the first with `active=True`, otherwise the first tab. Further `active=True`
flags are ignored. v1.15.1 left every marked tab selected. When none
were marked, it set `active` on the first compiled tab, and that flag
stayed set for later renders.

Every static panel is rendered, including an empty one, with
`aria-labelledby` set to the tab id and `tabindex="0"`. Each tab button is
`type="button"`. `icon` is an icon name and renders an SVG. v1.15.1 printed
the name as text inside `<span class="mr-2">`. The shipped stylesheet no
longer contains `.mr-2`.

HTMX tabs share one panel, `#<tag_id>-tab-content`, labelled by the active
tab. That tab has `hx-trigger="load, click"`. The others have no
`hx-trigger`, so they load on click. v1.15.1 set no `hx-trigger`, and the
active panel stayed empty until a click. Config mode still renders no icon.
`TabConfig` has no icon field.

Inside a right-to-left container (`dir="rtl"` on the tabs element or an
ancestor), ArrowLeft moves to the next tab and ArrowRight to the previous.
The direction is read on each key press. Home and End stay the same. The
icon mirror from [#736](https://github.com/alpininsight/insight-ui/pull/736)
does not change these keys.

Before, `id` and `label` were ignored, an icon name was printed as text, and
the active HTMX tab did not load:

```text
{% load layout_tags %}
{% tabs id="settings" label="Settings" %}
    {% tab id="general" label="General" icon="cog-6-tooth" active=True request_url="/settings/general/" %}{% endtab %}
    {% tab id="security" label="Security" active=True request_url="/settings/security/" %}{% endtab %}
{% endtabs %}
```

After, the group id is `settings`, the tablist is labelled `Settings`, the
icon is an SVG, only General is selected, and General requests its URL on
load. A second `active=True` does not select Security.

Search: `{% tabs`, `{% tab`, `TabsConfig(`, `role="tab"`, `data-insight-tabs`
and `mr-2`.

## Template tags and configs

### Keyword arguments only

Every config dataclass takes keyword arguments only. A positional call raises
`TypeError`. Field order is no longer part of the API, so a new or reordered
field cannot shift the meaning of an existing call. `name` on field configs
moved this way in 2.0, and Python would not have reported it.

Before:

```python
IconConfig("home", "s")
NavbarLinkConfig("Start", "/")
```

After:

```python
IconConfig(name="home", size="s")
NavbarLinkConfig(text="Start", request_url="/")
```

Template tags are not affected; their arguments were keywords already.

Search: `Config\(\s*[^)\s=]+\s*[,)]` (regex) finds calls that open with a
positional argument. Any that are missed raise `TypeError` with the class name
on first use.

### Dictionaries are rejected

[#688](https://github.com/alpininsight/insight-ui/pull/688).

`build_config()` raises `TypeError` unless `config` is a dataclass instance.
The private coercion helpers are gone. Nested dicts inside a list are not
turned into configs either. Build the dataclasses in the view.

Before:

```python
context = {"alert": {"message": "Saved", "type": "success"}}
```

```text
{% alert config=alert %}
```

After:

```python
from insight_ui.configs import AlertConfig

context = {"alert": AlertConfig(message="Saved", severity="success")}
```

The same holds for fields that hold other configs, such as `items`, `icon`,
`htmx`, `image` or `actions`, whether they come inside a config or as a tag
argument. A config checks its values when it is created: URL schemes, required
fields, allowed values. A dict in its place would skip all of that, so it
raises `TypeError` when the outer config is created. The message names the
field and the config to use, e.g.
`StepperConfig.items[0] must be StepperItemConfig, got dict.`

Some components rendered such dicts without complaint, because their templates
read the keys directly: accordion items, the images of `card`, `app_card` and
`flip_card`, bullet point list items and their `htmx`, checkbox group items and
stepper items. Most others failed later with an unclear `AttributeError`.

Before:

```python
context = {"steps": [{"title": "Cart", "status": "completed"}, {"title": "Payment", "status": "current"}]}
```

```text
{% stepper items=steps %}
```

After:

```python
from insight_ui.configs import StepperItemConfig

context = {
    "steps": [
        StepperItemConfig(title="Cart", status="completed"),
        StepperItemConfig(title="Payment", status="current"),
    ],
}
```

Search: `config=` in templates whose view puts a `dict` in that variable, and
calls that used to rely on dict coercion. For nested fields: views that build
lists of dicts for `items=`, `links=`, `actions=` or similar arguments, and
`icon=`, `htmx=` or `image=` values written as dicts.

### Map datasets and markers are configs

In 1.x, `{% geo_map %}` wrote its datasets into the map script as Python text.
Only dicts came out as valid JavaScript, so maps were built from dicts. The
map now reads its data as JSON, and datasets and markers must be
`GeoMapDatasetConfig` and `GeoMapMarkerConfig`. A dict raises `TypeError`,
and the message names the config to use.

Before:

```python
context = {
    "datasets": [
        {"name": "offices", "type": "marker", "data": [{"title": "HQ", "lat": 52.52, "lon": 13.405}]},
    ],
}
```

```text
{% geo_map datasets=datasets %}
```

After:

```python
from insight_ui.configs import GeoMapDatasetConfig, GeoMapMarkerConfig

context = {
    "datasets": [
        GeoMapDatasetConfig(
            name="offices",
            type="marker",
            data=[GeoMapMarkerConfig(title="HQ", lat=52.52, lon=13.405)],
        ),
    ],
}
```

The template stays the same.

Search: `geo_map` in templates, then the views that fill its `datasets`.

### Config fields are named by their role

A field that holds another config is named after its role, without a
`_config` suffix, and in the snake case of the class name. Four fields did
not follow this:

| Config | Before | After |
| --- | --- | --- |
| `HeroConfig` | `badge_config` | `badge` |
| `ToggleViewConfig` | `table_config` | `table` |
| `ToggleViewConfig` | `view_radio_config` | `view_switch` |
| `NavbarConfig` | `usermenu` | `user_menu` |

`TableConfig.empty_msg` is now `empty_text`, like the other `*_text`
fields.

The `hero` and `toggle_view` tag arguments change the same way. The old names
raise `TypeError`.

Before:

```python
NavbarConfig(usermenu=UserMenuConfig(links=links))
```

After:

```python
NavbarConfig(user_menu=UserMenuConfig(links=links))
```

Search: `badge_config=`, `table_config=`, `view_radio_config=`, `usermenu=` and `empty_msg`.

### Severity

[#720](https://github.com/alpininsight/insight-ui/pull/720).

| v1.15.1 | 2.0 |
| --- | --- |
| `AlertConfig.type` and `{% alert type= %}` | `severity` |
| `InfoboxConfig.info_type` and `{% infobox info_type= %}` | `severity` |
| `StatusScreenConfig.status` and `{% status_screen status= %}` | `severity` |
| `AlertType`, `ALERT_TYPE_VALUES`, `validate_alert_type` | `Severity`, `SEVERITY_VALUES`, `validate_severity` |

The values are still `info`, `success`, `warning` and `error`. `"danger"`
raises `ValueError` and the message tells you to use `"error"`. Map Django
message tags onto `error`, not `danger`.

Button and badge `type` are not part of this rename; they became `color`, see
[Button and badge color and variant](#button-and-badge-color-and-variant).

Before:

```python
from insight_ui.configs import AlertConfig

AlertConfig(message="Saved", type="error")
```

```text
{% load insight_tags %}
{% alert message="Saved" type="error" %}
{% infobox message="Tip" info_type="info" %}
{% status_screen title="Done" status="success" %}
```

After:

```python
from insight_ui.configs import AlertConfig

AlertConfig(message="Saved", severity="error")
```

```text
{% load insight_tags %}
{% alert message="Saved" severity="error" %}
{% infobox message="Tip" severity="info" %}
{% status_screen title="Done" severity="success" %}
```

Search: `info_type=`, `AlertType`, `ALERT_TYPE_VALUES`, `validate_alert_type`,
`{% alert`, `{% infobox` and `{% status_screen`. On those tags, look for
`type=` and `status=`. Leave `{% button type=` and `{% badge type=` in place.

### Stepper status

[#721](https://github.com/alpininsight/insight-ui/pull/721) and
[#698](https://github.com/alpininsight/insight-ui/pull/698).

`StepperConfig.items` is still `items`. The rename to `steps` is only
`MinimalStepperConfig`.

| v1.15.1 | 2.0 |
| --- | --- |
| `StepperItemConfig(success=True)` | `status="completed"` |
| `StepperItemConfig(current=True)` | `status="current"` |
| `StepperItemConfig(failed=True)` | `status="failed"` |
| omitted booleans | `status="pending"` (the default) |
| minimal step `"active"` | `"current"` |
| minimal step `"success"` | `"completed"` |
| minimal step `""` | `"pending"` |
| minimal step `"failed"` | `"failed"` |
| `MinimalStepperConfig.items` | `steps` |
| `current_step_status` default `"active"` | `"current"` |

The failed icon on `minimal_stepper` is `x-mark`. v1.15.1 used the `danger` icon.

Before:

```python
from insight_ui.configs import MinimalStepperConfig, StepperItemConfig

StepperItemConfig(title="Address", success=True)
MinimalStepperConfig(items=["success", "active", ""])
```

```text
{% load insight_tags %}
{% minimal_stepper items=states %}
```

After:

```python
from insight_ui.configs import MinimalStepperConfig, StepperItemConfig

StepperItemConfig(title="Address", status="completed")
MinimalStepperConfig(steps=["completed", "current", "pending"])
```

```text
{% load insight_tags %}
{% minimal_stepper steps=states %}
```

Search: `success=True` and `failed=True` on `StepperItemConfig`, `items=` on
`{% minimal_stepper` and `MinimalStepperConfig`, and the strings `"active"`
and `"success"` in step lists. `{% stepper items=` stays valid.

### The `diff` filter is replaced by `text_diff` and `code_diff`

[#782](https://github.com/alpininsight/insight-ui/pull/782).

The `diff` template filter is removed, and so are `file_template` and `styles`
in `insight_ui.utils.diff`, which now holds the diff functions of the new tags.
It returned HTML with inline styles and marked changes by color, and it lost
line breaks and indentation. Two tags replace it:

- `{% text_diff before=... after=... %}` marks changed words for any reader:
  removed words struck through, added words underlined, each announced to
  screen readers. A legend below the text explains the markings
  (`show_legend=False` hides it).
- `{% code_diff before=... after=... language="python" %}` shows a short
  snippet as a unified diff in a code block, with `+` / `-` markers per line
  and syntax highlighting. In a changed line that resembles its counterpart,
  the changed part (e.g. one attribute) is marked as well. It needs
  `INSIGHT_UI["load_prism"]`.

Before:

```text
{{ old_text|diff:new_text|safe }}
```

After:

```text
{% text_diff before=old_text after=new_text %}
{% code_diff before=old_code after=new_code language="python" %}
```

Both tags escape their input; drop `|safe`. The code block element accepts two
new data attributes: `data-diff` for diff content (with optional
`data-diff-marks` for changed parts inside lines; a diff has no copy button)
and `data-copy="false"` to hide the copy button of a normal code block.

Search: `|diff:` and imports of `file_template` or `styles` from
`insight_ui.utils.diff`.

### Markdown shows HTML tags as text

The `markdownify` filter renders `InfoboxConfig.message` and the paragraphs of
`PageHeaderConfig.description`. For a plain string it still renders Markdown
formatting, but HTML tags in the text are shown as text, and links and images
with a scheme outside the URL fields' list (links: `http`, `https`, `mailto`,
`tel`; images: `http`, `https`, `data`) keep their text but lose the URL.
Relative URLs are unchanged. A safe string is trusted as before and may contain
HTML; a literal written in a template is safe in Django.

Before:

```python
InfoboxConfig(message='Read the <a href="/guide/" class="font-bold">guide</a>.')
```

After:

```python
InfoboxConfig(message="Read the [guide](/guide/).")
InfoboxConfig(message=mark_safe('Read the <a href="/guide/" class="font-bold">guide</a>.'))
```

Search: HTML tags in `message=` of `InfoboxConfig` and `{% infobox %}`, in
`description=` of `PageHeaderConfig` and `{% page_header %}`, and host
templates that use `|markdownify`.

### Button and badge color and variant

[#733](https://github.com/alpininsight/insight-ui/pull/733).

`ButtonConfig.type` mixed the color with the look (`"link"`), and `outline` /
`subtle` were two booleans that could both be set. A button now has a `color`
and a `variant`:

| Field | Values | Default |
| --- | --- | --- |
| `color` | `primary`, `secondary`, `light`, `info`, `success`, `warning`, `danger` | `primary` |
| `variant` | `solid`, `outline`, `subtle`, `link`, `plain` | `solid` |

`light` is for buttons on dark or colored surfaces. `plain` is an icon-style
button in the text color. `link` and `plain` ignore the color.

| v1.15.1 | 2.0 |
| --- | --- |
| `type="primary"` (any color) | `color="primary"` |
| `outline=True` / `subtle=True` | `variant="outline"` / `variant="subtle"` |
| `type="link"` | `variant="link"` |
| `type="neutral"` | `color="light"` on dark or colored surfaces, otherwise `variant="plain"` |
| `ButtonType`, `BUTTON_TYPE_VALUES`, `validate_button_type` | `ButtonColor` / `ButtonVariant`, `BUTTON_COLOR_VALUES` / `BUTTON_VARIANT_VALUES`, `validate_button_color` / `validate_button_variant` |

A badge has `color` (`primary`, `secondary`, `neutral`, `info`, `success`,
`warning`, `danger`) and `disabled`. `type="disabled"` becomes
`disabled=True`. `BadgeType`, `BADGE_TYPE_VALUES` and `validate_badge_type`
are replaced by `ColorType`, `COLOR_TYPE_VALUES` and `validate_color_type`.

Before:

```python
ButtonConfig(label="Cancel", type="secondary", outline=True)
BadgeConfig(label="Archived", type="disabled")
```

After:

```python
ButtonConfig(label="Cancel", color="secondary", variant="outline")
BadgeConfig(label="Archived", color="neutral", disabled=True)
```

`disabled=True` no longer replaces the color. The look comes from
`aria-disabled="true"` (or a native `disabled` set by a script), so a button
that JavaScript enables again shows its color. Combinations that used to be ignored
now raise `ValueError`: `external=True` without `request_url`, and `on_click` or
`button_type` together with `request_url`.

The CSS classes follow the same split. `.btn` alone is a solid primary button;
color and variant are modifiers:

| v1.15.1 | 2.0 |
| --- | --- |
| `btn-primary` | `btn btn-primary` |
| `btn-outline-primary` | `btn btn-outline btn-primary` |
| `btn-subtle-primary` | `btn btn-subtle btn-primary` |
| `btn-neutral`, `btn-outline-neutral` | `btn btn-light`, `btn btn-outline btn-light` |
| `btn-subtle-neutral` | `btn btn-plain` |
| `btn-disabled`, `btn-outline-disabled`, `btn-subtle-disabled` | the `disabled` attribute or `aria-disabled="true"`; `.btn-disabled` remains for labels styled as buttons |

Search: `type=` on buttons and badges, `outline=`, `subtle=`, `ButtonType`,
`BadgeType` and `btn-` classes in host templates, CSS and tests.

### Bullet point list status

`BulletPointItemConfig` uses the stepper's status values instead of the
`completed` and `current` booleans. `failed` is new and shows an x-mark in the
danger color.

Before:

```python
BulletPointItemConfig(title="Payment", completed=True)
BulletPointItemConfig(title="Review", current=True)
```

After:

```python
BulletPointItemConfig(title="Payment", status="completed")
BulletPointItemConfig(title="Review", status="current")
```

`status` defaults to `pending`; unknown values raise `ValueError`.

`request_url` is a URL, like on every other component. v1.15.1 resolved it as
a URL name with `{% url %}` for `href` but sent it unchanged as `hx-get`, so a
plain URL produced no link. Pass `reverse("name")` where you passed a name.
Items without `request_url` and the current item render as a `<div>`, not as an
`<a>` without `href`. `aria-current="step"` moves from the link to the `<li>`.

Search: `completed=` and `current=` on `BulletPointItemConfig`, and
`request_url=` values without a `/`.

### `flip_card` tag arguments

[#707](https://github.com/alpininsight/insight-ui/pull/707).

`back_title` and `back_actions` were already fields on `FlipCardConfig`.
The tag now accepts them. `back_style` was a tag argument the config never
stored. Passing it already raised `TypeError` inside `build_config`. The
argument is no longer on the tag.

`tags` on `app_card` and `flip_card` are `list[BadgeConfig]`, and the
templates already rendered them with `{% badge config=tag %}` in v1.15.1.
A list of strings did not become badges.

Search: `back_style=`.

### Corner ribbon colors

[#784](https://github.com/alpininsight/insight-ui/pull/784).

`corner_ribbon` fills like a solid button: `color` picks the fill and the text
takes the color made for it, through the same `.control-{color}` classes as
toggles and radio blocks. `foreground_color` is gone; a free text color on a
colored band could fail contrast. v1.15.1 put white text on the decorative
family color, which was not readable on every color. `neutral` fills with the
raised surface and body text. A linked ribbon darkens on hover like a button.

`aria_label` is gone as well: the ribbon's `text` is its accessible name, so
what people see is what screen readers announce and speech control can find.
Write the purpose into the text, e.g. "Request a beta test" instead of a short
"Beta" with a longer label.

Before:

```text
{% corner_ribbon text="Beta" color="warning" foreground_color="primary" %}
```

After:

```django
{% load insight_tags %}
{% corner_ribbon text="Beta" color="warning" %}
```

Search: `foreground_color` and `aria_label` on `corner_ribbon`, and selectors on
the ribbon's `bg-insight-*` or `text-white` classes.

### Navbar brand link name

[#786](https://github.com/alpininsight/insight-ui/pull/786).

The brand link in the navbar has no `aria-label` anymore, and
`NavbarBrandConfig.aria_label` is removed. Its name is what it shows: the
wordmark of its `BrandMarkConfig`. v1.15.1 named it with `aria_label` or only
`primary_text`, so "Django Insight UI" was announced as "Django", and speech
control could not find it by the visible words. Next to a wordmark the logo is
decorative (`alt=""`), so it is not read twice; a mark without text keeps the
logo's `alt` as the link name.

Search: `NavbarBrandConfig(` with `aria_label=`, and tests that look up the
brand link by `aria-label`.

### Content fields are escaped

These fields rendered their value as raw HTML and now escape it like any
other Django variable:

| Config | Field |
| --- | --- |
| `ArticleConfig` | `content` |
| `CardConfig`, `AppCardConfig` | `content` |
| `FlipCardConfig` | `content`, `back_content` |
| `LiveContentConfig`, `WebSocketConfig` | `initial_content` |
| `TableConfig` | every cell in `rows` |

A plain string with tags now shows the tags as text. Text from users or the
database is safe in these fields without further steps. For HTML you trust,
pass a safe string: `mark_safe()` for fixed markup, `format_html()` when the
markup contains values, because it escapes those. A literal written in a
template, such as `{% card content="<em>Note</em>" %}`, is already safe in
Django and keeps rendering as HTML.

Before:

```python
CardConfig(title="Order", content=f"<strong>{order.customer}</strong>")
TableConfig(rows=[[user.name, '<a href="/edit/">Edit</a>']])
```

After:

```python
from django.utils.html import format_html
from django.utils.safestring import mark_safe

CardConfig(title="Order", content=format_html("<strong>{}</strong>", order.customer))
TableConfig(rows=[[user.name, mark_safe('<a href="/edit/">Edit</a>')]])
```

Search: the configs above with `content=`, `back_content=`,
`initial_content=` or `rows=` built in Python, and template variables passed
to `content=`, `back_content=` or `initial_content=` on these tags.

## Forms

### `FormFieldConfig` is gone

[#692](https://github.com/alpininsight/insight-ui/pull/692).

`FormFieldConfig`, `FormFieldType`, `FORM_FIELD_TYPE_VALUES` and
`validate_form_field_type` are removed. `FormConfig.fields` takes the concrete
configs. Anything else raises `TypeError`. A subclass of one of those configs
is accepted. The public names are `FORM_FIELD_CONFIGS` and `FormField`.

| `FormFieldConfig.input_type` | Replacement |
| --- | --- |
| `text`, `password`, `email`, `number`, `tel`, `url`, `date` | `InputFieldConfig(name=..., input_type=...)` |
| `textarea` | `TextareaConfig` |
| `select` | `SelectConfig` |

`SelectConfig` has no `placeholder` field. It did not have one in v1.15.1
either. `FormFieldConfig` did. A prompt is an option whose key is
`placeholder`. That option submits an empty value. `InputFieldConfig` and
`TextareaConfig` still have `placeholder`.

`explanation` is gone from every field; see
[Help, error and disabled texts](#help-error-and-disabled-texts).

Before:

```python
from insight_ui.configs import FormFieldConfig

FormFieldConfig(input_type="password", name="password", label="Password")
FormFieldConfig(input_type="textarea", name="note", label="Note")
FormFieldConfig(input_type="select", name="country", label="Country", placeholder="Choose")
```

After:

```python
from insight_ui.configs import InputFieldConfig, SelectConfig, TextareaConfig

InputFieldConfig(name="password", input_type="password", label="Password")
TextareaConfig(name="note", label="Note")
SelectConfig(name="country", label="Country", options={"placeholder": "Choose", "de": "Germany"})
```

Search: `FormFieldConfig`, `FORM_FIELD_TYPE_VALUES`, `validate_form_field_type`,
`FormFieldType`.

### `name` is required

[#692](https://github.com/alpininsight/insight-ui/pull/692).

Every field config needs `name`, including `CheckboxConfig`.
It must be a non-empty string. `None` and `""` raise `ValueError` in
`__post_init__`. A missing template variable rendered into an attribute
becomes `""` and fails the same check.

v1.15.1 field configs started with `tag_id`, then `name`, and both defaulted
to `None`. Positional calls like the one below now raise `TypeError`, see
[Keyword arguments only](#keyword-arguments-only).

Before:

```python
InputFieldConfig("email-id", "email")
```

After:

```python
InputFieldConfig(name="email", tag_id="email-id")
```

Search: `InputFieldConfig(`, `TextareaConfig(`, `SelectConfig(`,
`CheckboxConfig(` and the other field configs.

### Empty required values

[#697](https://github.com/alpininsight/insight-ui/pull/697).

These fields raise `ValueError` at construction when they are empty or `None`.
`ButtonConfig.label` is included for icon-only buttons. The label is the
accessible name.

- `ButtonConfig.label`
- `ImageConfig.url`, `CarouselImageConfig.url`, `CarouselConfig.item_template`
- `ModalConfig.id`, `MessageDialogConfig.message`
- `CheckboxItemConfig.tag_id`
- `name` on `BaseFormFieldConfig`, `CheckboxGroupConfig`, `RadioGroupConfig`, `RadioBlockConfig`
- `DropdownConfig.tag_id`, `DropdownItemConfig.request_url`
- `UserMenuLinkConfig.request_url`
- `TabConfig.tag_id` and `TabConfig.request_url`
- `AccordionConfig.tag_id`, `RingCarouselConfig.tag_id`, `ToggleViewConfig.tag_id`, `ChartConfig.tag_id`
- `request_url` on `LiveContentConfig`, `WebSocketConfig`, `ChatConfig`, `InfiniteScrollConfig`, `PaginationConfig`
- `FilterConfig.name`, `QueryBuilderFieldConfig.field`
- `BadgeListConfig.tag_id` and `BadgeListConfig.label`
- `BreadcrumbItemConfig.text`, and `request_url` on every breadcrumb item except the last one, which is the
  current page. `BreadcrumbsConfig` names the item without a URL. Link a level without a page of its own to the
  nearest page, or leave it out.

Before:

```python
ButtonConfig(label="", icon_only=True)
```

After:

```python
ButtonConfig(label="Close", icon_only=True)
```

Search: `label=""` and `label=''` on buttons, and config calls whose id, name
or URL comes from a variable that can be empty.

[#722](https://github.com/alpininsight/insight-ui/pull/722).
`DataAttrConfig.name` is required and must match `[a-z0-9]+(-[a-z0-9]+)*`.
`testId` raises `ValueError`. Use `testid` or `test-id`.

Before:

```python
DataAttrConfig(name="testId")
```

After:

```python
DataAttrConfig(name="testid")
```

Search: `DataAttrConfig(`.

[#726](https://github.com/alpininsight/insight-ui/pull/726) renders the HTML
`required` attribute on `select`, `checkbox` and `toggle` when `required=True`.
The required asterisk is `aria-hidden="true"`. v1.15.1 used
`aria-label="Required"` on the input, select and textarea asterisk.

### URL schemes

[#774](https://github.com/alpininsight/insight-ui/pull/774).

URL fields of the configs accept relative URLs and the schemes of their kind.
Another scheme raises `ValueError` at construction for ordinary strings.
Lazy URLs, such as `reverse_lazy()`, are checked when they resolve, so a
module-level config can be imported before the URL configuration is ready.
Breadcrumb labels and non-final URLs are checked again on every render,
including lazy values; an empty ancestor URL or label raises `ValueError`.
Optional empty URL fields on other configs remain allowed.

| Field | Schemes besides relative URLs |
| --- | --- |
| Links and request endpoints: `request_url`, `href`, every other `*_url` | `http`, `https`, `mailto`, `tel` |
| Images: `url`, `url_dark`, `avatar_url`, `background_image_url` | `http`, `https`, `data` |
| `WebSocketConfig.request_url` | `ws`, `wss`, `http`, `https` |

`{% surface href=... %}` follows the link rule and now also accepts `tel`.

`FooterContactConfig.imprint` and `.privacy` are now `imprint_url` and
`privacy_url`, like every other URL field. `mail_url` is now `email`: it takes
the address, which is also the link text, and the link adds `mailto:`. An
email with `mailto:` or text that is no address raises `ValueError`.

Before:

```python
FooterContactConfig(mail_url="team@example.com", imprint="/imprint/", privacy="/privacy/")
```

After:

```python
FooterContactConfig(email="team@example.com", imprint_url="/imprint/", privacy_url="/privacy/")
```

Search: URL fields filled from data, e.g. user profiles, app links with an
own scheme such as `myapp://`, and `mail_url=` / `imprint=` / `privacy=` on `FooterContactConfig`.

### Help, error and disabled texts

[#746](https://github.com/alpininsight/insight-ui/pull/746).

`explanation` showed a tooltip icon next to the label. Tooltips are not
reachable by keyboard or touch, so it is replaced by `help_text`, a visible hint
below the field. Every form field has `help_text` and `error_text`: input,
textarea, select, checkbox, toggle, slider and multiselect, plus checkbox group,
radio group and radio block. `FilterConfig` has `help_text`.
`PaginationIppConfig.explanation` is removed without a replacement; the label
names the selector.

Before:

```python
SelectConfig(name="country", label="Country", options=countries, explanation="Where you live.")
```

After:

```python
SelectConfig(name="country", label="Country", options=countries, help_text="Where you live.")
InputFieldConfig(name="email", label="E-Mail", error_text="Enter a valid address.")
```

The texts are plain paragraphs below the field, linked with
`aria-describedby` in the order help, disabled reason, error. An `error_text`
also sets `aria-invalid="true"` and `aria-errormessage`. The IDs are
`<tag_id>-help`, `<tag_id>-disabled` and `<tag_id>-error`, or derived from
`name` without a `tag_id`. A checkbox group only links the texts, because a
plain fieldset does not support `aria-invalid`.

`disabled_reason` on form fields and on checkbox and radio options used to be a
hover tooltip. A disabled control can neither be focused nor show a tooltip, so
the reason is now visible text below the field or option. Buttons keep the
tooltip for now.

Radio groups and radio blocks render `role="radiogroup"` on their fieldset,
named by the legend through `aria-labelledby`. Checkbox and toggle templates
wrap the control and its texts in a `<div>`. The form's error container now has
`role="alert"` and `aria-atomic="true"`, so text swapped into it is announced.

Search: `explanation=`, `data-insight-tooltip` on form fields and selectors that
expect a checkbox or toggle `<input>` as the outermost element.

### Field IDs

[#777](https://github.com/alpininsight/insight-ui/pull/777).

Every form field takes its id from `tag_id`, otherwise from `name`. Input,
textarea, checkbox and toggle used to render no id without a `tag_id`, so their
label was not associated with the control; toggle and slider rendered
`id="None"`. The textarea label pointed at the `name` while the textarea had the
`tag_id`. The label and the derived ids (slider `_label`, `_min`, `_max`, and
`-help`, `-error`) now follow the same rule. The multiselect builds its ids
(`-label`, `-search`, `-listbox`, `-opt-<n>`, `-aria-status`) from the `tag_id`
too, and its tag accepts `tag_id=`. `name` stays the request parameter.

Before:

```django
{% load insight_tags %}
{% input_field name="email" label="E-Mail" %}      {# <input name="email">, label not associated #}
```

After:

```django
{% load insight_tags %}
{% input_field name="email" label="E-Mail" %}      {# <input id="email" name="email"> #}
{% input_field tag_id="billing-email" name="email" label="E-Mail" %}
```

Two fields with the same `name` on one page need their own `tag_id`, otherwise
the ids collide. Groups (checkbox group, radio group, radio block) already used
the `name` and are unchanged.

The search bar had fixed ids (`search`, `search-results`), which collided when
the navbar and the page both rendered one. `SearchBarConfig` now has `tag_id`
and `name`, both defaulting to `search`, so the markup only changes when you set
them. The results list is `<tag_id>-results`.

Search: two form fields with the same `name` and no `tag_id` on one page, and
selectors or scripts that look up a multiselect by `#<name>-…`.

## Markup selectors

[#734](https://github.com/alpininsight/insight-ui/pull/734),
[#713](https://github.com/alpininsight/insight-ui/pull/713) and
[#726](https://github.com/alpininsight/insight-ui/pull/726).

Footer section titles (`description`, Links, Contact) are `h2`. They were `h4`.

Sidebar headings stay in order and carry `data-sidebar-heading`. The title is
`h2` when it is set. The categories title is `h3` when a title is also set,
and `h2` when the title is omitted. A category heading is one level below the
categories title, or the same level as the section when that title is omitted.
v1.15.1 always used `h2`, then `h3`, then `h4`. A category heading is `h4`
only when both the title and the categories title are rendered. Style and
scripts should use `[data-sidebar-heading]`.

`{% sidebar mobile_behavior="drawer" %}` renders its content once. v1.15.1
rendered it twice: in the static sidebar and in a hidden copy for the mobile
drawer, so every id in it existed twice and the table of contents stayed empty
on small screens. The same element is now in the layout from the `lg`
breakpoint and a drawer below it. `#<side>-sidebar-mobile` and
`[data-mobile-drawer]` are gone; the open button's `aria-controls` names
`#<side>-sidebar`. Search: `sidebar-mobile` and `data-mobile-drawer` in host
CSS, scripts and tests.

`heading_level` on card, app card, flip card, accordion and infinite scroll
defaults to `3`, so an existing `h3` selector still matches until a host sets
another level. Allowed values are 2–6.

The skip link ("Jump to main content") is the first element of `<body>` in
`base.html`. It was rendered by `{% navbar %}`, so a page without the package
navbar had none, and when focused it was hidden behind the navbar.
`#main-content`, its target, has `tabindex="-1"`. When extending the package
base template, remove a duplicate host skip link to that destination. Retain
links to other host destinations. A layout that renders
`{% navbar %}` without extending `insight_ui/base.html` now needs its own.

Breadcrumbs are an `<ol>` in a `<nav aria-label="Breadcrumb">`. They were a `<ul>`, the label was
"Breadcrumb-Navigation" and the `nav` had a redundant `role="navigation"`. Update `nav ul` selectors and tests
that look for the old name; translate "Breadcrumb" if your locale needs it.

The icon wrapper is `<span class="inline-flex">`. It was a `<div>`.
Tooltip wrappers on input, select and textarea are `<span>`. They were
`<div>`. The accordion chevron wrapper is `[data-accordion-chevron]`.

Before:

```css
footer h4 { }
button > div { }
```

```html
<span aria-label="Required">*</span>
```

After:

```css
footer h2 { }
button .inline-flex { }
```

```html
<span aria-hidden="true">*</span>
```

[#736](https://github.com/alpininsight/insight-ui/pull/736) adds
`rtl:-scale-x-100` to directional arrow and chevron icons unless
`mirror_rtl` is set. Right-to-left pages mirror those icons.
`IconConfig.mirror_rtl` and the tag argument `icon_mirror_rtl` override it.

Search: `footer h4`, `button > div`, `aria-label="Required"`,
`data-accordion-chevron`.

### Toggle, switch, radio block and slider

[#778](https://github.com/alpininsight/insight-ui/pull/778).

Toggle buttons and radio blocks take a `variant`, like buttons. The default
`neutral` puts radio block options on a grey track and shows the selected one
as a raised light knob; a neutral toggle is faint grey while off and the same
knob while on. `subtle` uses a tint of `color` while off and fills the selected
choice with it; `outline` is outlined while off and filled while selected.
Before, a toggle and its options were filled in both states and only the shade
changed, so the state relied on color alone. The selected choice is also
semibold with heavier icon strokes.

Their label is a `.choice` with `.choice-{variant}` instead of `.btn` /
`.btn-solid` with `btn-primary`; a radio block is a `.choice-group-{variant}`.
The disabled look comes from the disabled input, so labels no longer carry
`btn-disabled`. The toggle's checkbox lies transparent on top of its label
instead of being `sr-only`. In forced colors mode the selected choice and the
switched-on track use the system highlight color.

The switch is 44×24 px: an outlined track with a small thumb while off, a
track in the control color with a larger thumb while on. The track is
`<span class="switch-track" aria-hidden="true">` and replaces the `after:`
utilities on the old span.

The slider track and thumb use the `-action` color instead of the decorative
`primary` color, and the focus ring of the single slider uses the focus color.

New: `variant` on toggle and radio block (`neutral`, `subtle`, `outline`;
`neutral` ignores the color), `color` on toggle, radio block and slider (button
colors, default `primary`), `color` and `variant` on `DropdownConfig` for its
button, and `icon_only=True` on the toggle. An icon-only toggle needs `icon` and `label`;
the label is its accessible name and tooltip.

Before:

```css
.btn.btn-primary.btn-s { }        /* toggle label */
label.btn-disabled { }
```

After:

```css
.choice.choice-neutral { }        /* or variant="outline" for the outlined look */
:disabled + .choice { }
```

Search: selectors or tests for `btn-disabled` or `btn-solid` on toggle and
radio block labels, `peer-checked` overrides, and the switch's `after:` thumb.

### Disabled buttons and links

[#718](https://github.com/alpininsight/insight-ui/pull/718) (links),
[#776](https://github.com/alpininsight/insight-ui/pull/776) (buttons).

`ButtonConfig(disabled=True)` keeps its color; see
[Button and badge color and variant](#button-and-badge-color-and-variant).
A disabled button or link renders `aria-disabled="true"` instead of the native
`disabled` attribute. It stays focusable, so keyboard and screen reader users
reach it and its `disabled_reason`, and the focus is not lost when a button
becomes disabled, e.g. "Next" on the last page. It renders no `href`,
`onclick`, `htmx_attributes` or `hx_*`. The base JavaScript blocks its click,
also by Enter and Space, so a disabled submit or reset button does nothing.
v1.15.1 omitted `href` on links and still wrote `disabled` plus the HTMX
attributes; buttons used `disabled`.

Before:

```html
<a disabled hx-get="/save/" hx-target="#main">Save</a>
<button type="submit" onclick="save()" disabled>Save</button>
```

After:

```html
<a aria-disabled="true">Save</a>
<button type="submit" aria-disabled="true">Save</button>
```

Re-render the component with `disabled=False` to enable it again and restore
its configured `href`, `onclick` or HTMX attributes. Removing `aria-disabled`
alone cannot restore attributes omitted from the disabled markup. A script
may still set the native `disabled` while a request runs; such a button looks
disabled as well.

Search: `a[disabled]`, `button[disabled]` and `:disabled` in host CSS, scripts
and tests, `.disabled = false` on package buttons, and tests that expect `hx-`
on a disabled link.

### Form error container and indicator

[#711](https://github.com/alpininsight/insight-ui/pull/711).

The error container id is `<tag_id>-error` when `FormConfig.tag_id` is set,
and `form-error` only when it is empty. The form indicator is
`find .htmx-indicator`, so only that form's indicator is shown.
`show_loading_indicator=False` omits it. v1.15.1 used `hx-indicator=".htmx-indicator"`,
which matched every indicator on the page.

Before:

```python
response["HX-Retarget"] = "#form-error"
```

After:

```python
response["HX-Retarget"] = "#contact-error"
```

Search: `#form-error`, `HX-Retarget` and `hx-target="#form-error"`.

## HTMX

[#718](https://github.com/alpininsight/insight-ui/pull/718).

### `HtmxConfig.trigger` is gone

The trigger is fixed by the component. Passing `trigger=` raises `TypeError`.

| Component | Trigger |
| --- | --- |
| Buttons and links | HTMX default for that element (click) |
| `form` | `submit` |
| `generic_filter` | `submit, change` |
| `live_content` | `load, every <interval>s` |
| Search bar | the form default, so the button and Enter submit |

Before:

```python
HtmxConfig(request_url="/search/", target="#results", trigger="keyup changed delay:300ms")
```

After, drop `trigger` for the component default, or render your own element
and pass the trigger to the tag:

```python
HtmxConfig(request_url="/search/", target="#results")
```

```text
{% load insight_tags %}
{% htmx_attributes htmx trigger="keyup changed delay:300ms" %}
```

Search: `HtmxConfig(` and `trigger=`.

### `htmx_config` is now `htmx`

`ButtonConfig`, `FormConfig`, `SearchBarConfig` and `GenericFilterConfig`
named their `HtmxConfig` field `htmx_config`. Every other component calls it
`htmx`, so these four follow. The tag arguments of `button`, `form`,
`search_bar` and `generic_filter` change the same way. The old name raises
`TypeError`.

Before:

```python
ButtonConfig(label="Delete", htmx_config=HtmxConfig(request_url="/items/7/delete/", method="post"))
```

```text
{% button label="Load" htmx_config=htmx %}
```

After:

```python
ButtonConfig(label="Delete", htmx=HtmxConfig(request_url="/items/7/delete/", method="post"))
```

```text
{% button label="Load" htmx=htmx %}
```

Search: `htmx_config`.

### `swap_method` is applied

These templates used to read a `swap` attribute that `HtmxConfig` does not
have, so they always wrote `innerHTML`. They now write `swap_method`
(default `innerHTML`):

- navbar links (the user menu already read `swap_method`)
- footer links
- `sidebar_nav`
- search bar
- `generic_filter`
- `form`
- `bullet_point_list`

A config that set `swap_method="outerHTML"` on one of these components used
to be ignored. It is now sent. Dropdown and breadcrumbs already honored
`swap_method` in v1.15.1.

Search: `swap_method=` on navbar, footer, sidebar, search, generic filter,
form and bullet list configs.

### `hx-push-url="false"` is omitted

When `push_url` is false, `htmx_attributes` leaves the attribute off. HTMX
then inherits `hx-push-url` from an ancestor. An explicit `false` used to
block that.

This changed for dropdown items, navbar user-menu items and the search bar.
Buttons and breadcrumbs already omitted the attribute when `push_url` was
false. Navbar links, footer links, `sidebar_nav` and `generic_filter` still
force `hx-push-url="true"`.

The search bar no longer defaults `hx-indicator` to `#loading-indicator`.
Set `HtmxConfig.loading_indicator_id` when that request needs an indicator.

Before:

```html
<a hx-push-url="false" hx-get="/item/">Item</a>
```

After, with `push_url=False`, the attribute is absent. Set it on a wrapper
when a parent must not push:

```html
<div hx-push-url="false">
    <a hx-get="/item/">Item</a>
</div>
```

Search: `push_url=False` and `hx-push-url="false"` on dropdowns, the user
menu and the search bar.

A link button whose `HtmxConfig` has no `request_url` now requests the link
`href`. Setting both `ButtonConfig.request_url` and
`HtmxConfig.request_url` no longer warns. The HTMX URL is the config URL
when it is set.

### Live content, chat and tabs take an `HtmxConfig`

`live_content`, `chat` and `{% tabs %}` now render their requests through
`htmx_attributes` and accept an optional `htmx` for the shared options
(`vals`, `loading_indicator_id`, `swap_settle`, `confirm`,
`show_global_loading_indicator`, and where it fits `target`, `swap_method` and
`push_url`). What the mechanism needs stays fixed by the component:

| Component | Fixed by the component |
| --- | --- |
| `live_content` | URL, trigger `load, every <interval>s`, its own indicator |
| `chat` | URL, `hx-post`, target `#<tag_id>-response`, swap `beforeend` |
| `{% tabs %}` | tab URL, target `#<id>-tab-content`, swap `innerHTML`, trigger |

`LiveContentConfig.show_global_loading_indicator` is gone. Polling still stays
out of the global loading bar by default.

Before:

```text
{% live_content request_url="/stats/" show_global_loading_indicator=True %}
```

After:

```python
HtmxConfig(show_global_loading_indicator=True)
```

```text
{% live_content request_url="/stats/" htmx=htmx %}
```

`HtmxConfig.show_global_loading_indicator` now defaults to `None`, which keeps
the default of the component: shown for user actions, hidden for
`live_content`. `True` and `False` behave as before.

`chat` used the fixed IDs `response` and `msg`. They are now
`<tag_id>-response` and `<tag_id>-message`, with `tag_id` defaulting to
`chat`. The input name stays `msg`. Two chats on one page need different
`tag_id` values.

Tabs with `push_url=True` push the URL of a clicked tab. The active tab loads
on page view without pushing its fragment URL.

Search: `show_global_loading_indicator=` on `live_content`, `#response` and
`#msg` in host CSS, JavaScript or tests.

### `radio_block` takes an `HtmxConfig`

`RadioBlockConfig.hx_target_id` and `hx_swap_method` are gone. The options
send a request only when the block has an `htmx`, like the other components.
`request_url` stays the URL of that request.

| v1.15.1 | 2.0 |
| --- | --- |
| `hx_target_id="content"` | `htmx=HtmxConfig(target="#content")`, with the `#` |
| `hx_swap_method`, default `outerHTML` | `htmx.swap_method`, default `innerHTML` |
| `request_url` alone sent no request | Unchanged: no `htmx`, no request |

The default swap changes with the field. Set `swap_method="outerHTML"` to keep
replacing the target itself. A block with `htmx` needs a URL and `htmx.target`;
an `integrated=True` block is sent with its form, so `htmx` there raises
`ValueError` instead of being ignored.

Before:

```python
RadioBlockConfig(name="view", items=items, request_url="/products/", hx_target_id="products")
```

After:

```python
RadioBlockConfig(
    name="view",
    items=items,
    request_url="/products/",
    htmx=HtmxConfig(target="#products", swap_method="outerHTML"),
)
```

`toggle_view` sets target and swap of its view switch itself, as before: the
switch replaces the whole toggle view. Other options of the switch's
`HtmxConfig`, such as `push_url`, are kept.

Search: `hx_target_id` and `hx_swap_method`.

## Ring carousel

[#771](https://github.com/alpininsight/insight-ui/pull/771).

### `three_d_carousel` is `ring_carousel`

The name says what the carousel shows: items on a turning ring. The tag, the
config, the template and the script hook are renamed:

| Before | After |
|--------|-------|
| `{% three_d_carousel %}` | `{% ring_carousel %}` |
| `ThreeDCarouselConfig` | `RingCarouselConfig` |
| `carousels/3D_carousel.html` | `carousels/ring_carousel.html` |
| `insight-ui-3D-carousel.js`, `ThreeDCarousel` | `insight-ui-ring-carousel.js`, `RingCarousel` |
| `data-insight-3D-carousel` | `data-insight-ring-carousel` |

### Any content on the ring

Like `{% carousel %}`, the ring carousel renders each item with `item_template`,
which gets `item` and the page context. The default template shows a
`CardConfig` as card. `CarouselItemConfig` is gone.

| Before | After |
|--------|-------|
| `carousel_items=[CarouselItemConfig(...)]` | `items=[CardConfig(...)]` or any objects with `item_template` |
| `velocity` | `duration` (milliseconds of a turn, default 600) |
| - | `label` names the carousel |

Before:

```python
ThreeDCarouselConfig(
    tag_id="showcase",
    carousel_items=[CarouselItemConfig(title="Lamp", content="Brass, 40 cm")],
    velocity=800,
)
```

After:

```python
RingCarouselConfig(
    tag_id="showcase",
    items=[CardConfig(title="Lamp", content="Brass, 40 cm")],
    duration=800,
)
```

### Size and layout

- The carousel sizes itself: no parent with a fixed height is needed any more.
  The ring takes the width of the carousel; the items get the height of the
  tallest content, at most 70% of the window, above which the front item
  scrolls.
- The ring has as many places as fit the width, at most 12. With more items
  only those around the front one are shown; the others wait hidden at the
  back.
- Images and videos in an item shrink to its width; wider content is clipped,
  so neighbouring items never overlap.
- With `tilt` and without `face_camera` the radius grows with the item height,
  so the top corners of the tilted items keep apart.
- With `face_camera` and very few items (about 3), the items behind cover part
  of the front one; the ring without `face_camera` suits few items better.

### Markup and behaviour

- The `<style>` block in the template is gone; the classes
  `.ring-carousel*` in the stylesheet replace `.threeD_carousel`,
  `.item_wrapper` and `.item`.
- Only the front item can be focused and is read; the others are `inert`. The
  position is announced ("2 of 6"). Arrow keys, Home and End turn the ring
  from the controls; inside an item they are left to its content. A swipe
  turns the ring on touch screens.
- With a single item the controls are left out.
- Nothing is animated on page load or with reduced motion.

Search: `three_d_carousel`, `ThreeDCarouselConfig`, `3D_carousel`,
`data-insight-3D-carousel`, `carousel_items`, `CarouselItemConfig`,
`velocity=`, `.threeD_carousel` and `.item_wrapper`.

## Pagination

[#738](https://github.com/alpininsight/insight-ui/pull/738).

### HTMX is opt-in

v1.15.1 always sent HTMX requests into `#list-container`, included `#ipp` and
showed the global loading bar. Pagination now renders plain links. Pass an
`HtmxConfig` to swap the result instead; `include` sends further fields, for
example a filter form, with every request:

Before:

```python
PaginationConfig(request_url="/products/", current_page=page, surrounding_pages=pages)
```

After:

```python
PaginationConfig(
    request_url="/products/?q=chair",
    current_page=Paginator(products, 10).get_page(request.GET.get("page")),
    htmx=HtmxConfig(target="#list-container", push_url=True),
    include="#product-filter",
)
```

The tag builds the page URLs from `request_url` and keeps its query string, so
filters survive paging. `page_param` changes the parameter name (default
`page`). Without `htmx`, the page size selector gets an "Apply" button.

### `get_page` and `surrounding_pages` are gone

`insight_ui.utils.pagination` is removed. Use Django's
`Paginator(...).get_page(...)`. The visible page numbers now come from
`get_elided_page_range`; `on_each_side` (default 2) and `on_ends` (default 1)
replace `surrounding_pages`.

For an API that pages itself and only reports the total, page a range:

```python
page = Paginator(range(total), items_per_page).get_page(request.GET.get("page"))
```

### IDs and the page size selector

`ipp_config` is now `items_per_page`. The IDs are derived from `tag_id`
(default `pagination`): the page size form is `#<tag_id>-ipp` instead of
`#ipp`, and two paginations on one page no longer share IDs. The query
parameter of the selector is still `PaginationIppConfig.name` (default `ipp`).

Search: `get_page`, `surrounding_pages`, `ipp_config`, `#ipp` and
`#list-container`.

## Infinite scroll

[#772](https://github.com/alpininsight/insight-ui/pull/772).

`infinite_scroll` was rebuilt on Django's `Paginator`, like the pagination.
Its config, its next-page response and its markup changed.

| v1.15.1 | 2.0 |
| --- | --- |
| `items`, `page`, `has_next` | `current_page`, a Django `Page` |
| `tag_id` optional | `tag_id` required; the feed has this ID |
| `?page=` appended to `request_url` | The page parameter (`page_param`, default `page`) replaces only itself; other query parameters stay |
| `threshold` | Removed. It never reached the markup, and HTMX's `revealed` has no threshold |
| `auto_fetch` passed back in the URL | Set on the config of every request |
| Response: `infinite_scroll_items.html` with `items`, `has_next`, `page`, `request_url`, `auto_fetch`, `heading_level` | Response: `{% infinite_scroll_items config %}` with the same config as the feed |
| Fixed title/content card | `item_template` renders the inside of each item; the default shows `item.title` and `item.content` |
| — | `htmx` for shared options such as the indicator; URL, target, swap and history stay fixed |

The feed now holds only the item articles, with `aria-posinset` and
`aria-setsize`. The loading control follows the feed as
`#<tag_id>-more`. It appends the next page to the feed and is replaced out of
band by the response. While a request runs, the global loading indicator sets
`aria-busy` on the feed. After "Load more" the focus moves to the first new
item. The feed is no longer a live region.

While a request runs, the control shows "More content is loading..." unless
`htmx.loading_indicator_id` names an own indicator, and the "Load more" button
is disabled. The global loading bar runs as for other requests; turn it off
with `HtmxConfig(show_global_loading_indicator=False)`.

Before:

```python
InfiniteScrollConfig(request_url="/news/", items=first_items, page=2, has_next=True)
```

```python
# next-page view
render(request, "insight_ui/components/infinite_scroll_items.html", {
    "items": items, "has_next": has_next, "page": page + 1, "request_url": "/news/", "auto_fetch": "True",
})
```

After, one view for the page and for the requests of further pages:

```python
def news(request):
    page = Paginator(News.objects.all(), 10).get_page(request.GET.get("page"))
    feed = InfiniteScrollConfig(tag_id="news", request_url=reverse("news"), current_page=page)
    template = "news/_feed_page.html" if request.headers.get("HX-Request") else "news/index.html"
    return render(request, template, {"feed": feed})
```

```text
{# news/index.html #}
{% infinite_scroll config=feed %}

{# news/_feed_page.html #}
{% load insight_tags %}{% infinite_scroll_items config=feed %}
```

Search: `InfiniteScrollConfig(`, `infinite_scroll_items.html`, `threshold=`,
`has_next=` and `auto_fetch` in query strings.

## Query builder

The `query_builder` component was rebuilt. Its markup, its submitted parameters and
its Python helpers changed, so treat it as a new component.

| v1.15.1 | 2.0 |
| --- | --- |
| `QueryBuilderConfig(model_fields=[...])` | `QueryBuilderConfig(fields=[...])`, plus `tag_id`, `filters`, `request_url`, `param_name`, `max_filters`, `htmx` and `show_summary` |
| `QueryBuilderFieldConfig` without `operations` | `operations` is required; a `choice` field also needs `values` |
| A host view named `get_allowed_operators`, reversed by the template | Not needed. The field definitions are rendered into the page. |
| A JSON `custom_filters` parameter, the page is reloaded by a script | A plain GET form with `filters-<n>-field`, `-operator`, `-value` and `-logic`, or HTMX with `htmx=HtmxConfig(...)` |
| `insight_ui.utils.query_builder_utils` | `insight_ui.utils.query_builder` |
| `get_filter_settings_for_field()` | Removed |
| `build_dynamic_query(filters)` returning `(Q, {}, {})` | `build_query(parse_filters(request.GET, config))` returning a `Q` |

`parse_filters` takes the config, so it reads the same `param_name` and stops at
the same `max_filters` (default 20) as the form. It keeps only filters whose
field, operator and value the field configs allow, and converts values to the
field type. `build_query` keeps the
submitted order and binds AND tighter than OR: "A AND B OR C" is
"(A AND B) OR C". v1.15.1 grouped the filters by field first.

Field, condition and value are required in the browser, so an incomplete
filter is not sent. With active filters a Reset link loads `request_url`
without them. `describe_filters(filters, fields)` returns the active
filters as a sentence with the labels, e.g. for a page title or an HTMX
response; `show_summary=True` renders it below the form.

Before:

```python
from insight_ui.utils.query_builder_utils import build_dynamic_query

filters = json.loads(request.GET.get("custom_filters", "[]"))
query, _, _ = build_dynamic_query(filters)
context["query_builder"] = QueryBuilderConfig(model_fields=FIELDS)
```

After:

```python
from insight_ui.utils.query_builder import build_query, parse_filters

config = QueryBuilderConfig(tag_id="book-filter", fields=FIELDS)
config.filters = parse_filters(request.GET, config)
books = Book.objects.filter(build_query(config.filters))
context["query_builder"] = config
```

Remove the `get_allowed_operators` view and its URL pattern.

Search: `model_fields=`, `query_builder_utils`, `get_filter_settings_for_field`,
`build_dynamic_query`, `get_allowed_operators` and `custom_filters`.

## Carousel

[#770](https://github.com/alpininsight/insight-ui/pull/770).

### One carousel for any content

The carousel only provides the browsing now. Each item is rendered with
`item_template`, which gets `item` and the page context (`request`, `user`,
`csrf_token`). Cards and images are shipped item templates; the
`image_carousel` tag is gone.

| Before | After |
|--------|-------|
| `CardCarouselConfig` | `CarouselConfig` |
| `ImageCarouselConfig` | `CarouselConfig(item_template="insight_ui/components/items/image_item.html")` |
| `ImageCarouselItemConfig` | `CarouselImageConfig` |
| `carousel_items=` | `items=` |
| `ImageCarouselItemConfig.description` | `CarouselImageConfig.caption` |
| `{% image_carousel %}` | `{% carousel %}` with the image item template |

Before:

```python
ImageCarouselConfig(
    carousel_items=[ImageCarouselItemConfig(url="/img/lake.jpg", alt="Lake at dawn", description="Lake Constance")],
)
```

After:

```python
CarouselConfig(
    items=[CarouselImageConfig(url="/img/lake.jpg", alt="Lake at dawn", caption="Lake Constance")],
    item_template="insight_ui/components/items/image_item.html",
)
```

Own content needs no config per item:

```python
CarouselConfig(items=Product.objects.filter(featured=True), item_template="shop/product_slide.html")
```

The caption is a `<figcaption>` below the image instead of text over it. It is
as wide as the image (at least 12rem) and starts at the text edge, which reads
better over several lines; `center_caption=True` centers a short caption.
Every image is shown whole and centered on a stage of the same height (60vh,
at most 4:3 of the item width), so the captions of a page line up.

### Items per page

`items_per_slide` is the maximum now. With `min_item_width` (a CSS length such
as `"16rem"`), a narrow carousel shows fewer items per page, down to one.
Without it, the carousel shows `items_per_slide` items at every width, as
before.

### Markup

- The script builds the page dots; the server renders an empty
  `.carousel-dots`. Each dot is a 24px button labelled "Go to page n", and the
  current one has `aria-current="true"`. When the dots do not fit, the script
  hides them and shows the page number instead, so `.carousel-index-text` is
  always rendered and `hidden` without `show_index`.
- Only the current dot is in the tab order. Arrow keys, Home and End on a dot
  change the page and move the focus to the new dot; on the arrow buttons they
  change the page. Inside an item the keys are left to its content.
- The track sits in a `.carousel-viewport`. From `sm` on, the arrows sit beside
  it instead of over the items; below `sm` they sit in the row with the dots.
- Items on other pages are `inert`, so the keyboard focus stays on the visible
  page.
- The carousel is a `role="region"` with `aria-roledescription="carousel"`;
  `label` names it.
- The templates `carousels/card_carousel.html` and
  `carousels/image_carousel.html` are removed; `carousel.html` replaces both.

Search: `image_carousel`, `CardCarouselConfig`, `ImageCarouselConfig`,
`ImageCarouselItemConfig`, `carousel_items`, `card_carousel.html` and
`.carousel-dot`.

### Toggle view shows any items

[#781](https://github.com/alpininsight/insight-ui/pull/781).

`toggle_view` takes `items` and `item_template` like the carousel. The grid and
the carousel view render each item with the template, which gets `item` and the
page context; the default renders a `CardConfig` as a full card. v1.15.1 passed
only title, subtitle, content and actions of each card, so images and
`heading_level` were lost.

| Before | After |
|--------|-------|
| `cards=[CardConfig(...)]` | `items=[CardConfig(...)]` or any objects with `item_template` |
| view value `"card"` | `"grid"` |
| `current_view=` | removed; it was never read. The switch's `current_value` picks the view |
| `view_switch=None` | `view_switch` is required |

The grid fills as many columns as fit, each at least `min_item_width` wide
(`18rem` by default); the carousel view gets the same width. Each value of the
switch's items must be `"grid"`, `"table"` or `"carousel"`, and offering
`"table"` needs `table`; otherwise `ToggleViewConfig` raises `ValueError`.
Before, an unknown value showed the table, and a missing table showed an empty
one. The content no longer is an `aria-live` region: the whole component is
replaced on a switch, and the live region was never announced.

Before:

```python
ToggleViewConfig(
    tag_id="products",
    cards=cards,
    table=table,
    view_switch=RadioBlockConfig(name="view", items=[RadioItemConfig(value="card"), RadioItemConfig(value="table")]),
    current_view="card",
)
```

After:

```python
ToggleViewConfig(
    tag_id="products",
    items=cards,
    table=table,
    view_switch=RadioBlockConfig(name="view", items=[RadioItemConfig(value="grid"), RadioItemConfig(value="table")]),
)
```

Search: `ToggleViewConfig`, `toggle_view` with `cards=` or `current_view=`, and
`value="card"` in its view switch.

## Checked, and not a 2.0 break

These showed up in earlier notes. The current tree does not do them.

- [#696](https://github.com/alpininsight/insight-ui/pull/696) removed `None`
  from list-argument annotations. It did not add a runtime rejection. Omit
  the argument, or pass `[]`. `ensure_list()` still turns `None` into `[]`
  for the descriptions that use it.
- `login.html` is unchanged since v1.15.1, including its `flex flex-1`
  content child. `content_fill` is still only read by `base.html`. The login
  template does not take that variable.
- Links that open a new tab add a hidden "(opens in a new tab)" after their
  text: buttons with `external=True` (an icon-only one in its `aria-label`),
  navbar and footer links and `{% surface href=… external=True %}`. The
  visible text is unchanged; tests that compare the full text content of such
  a link see the extra words. `NavbarLinkConfig.external` is new: the navbar
  template read it before, but the config had no such field; footer links,
  which use the same config, now honor it too.
- Disabled previous/next pagination buttons pass `disabled_reason=""`; their
  label already states the reason, so they do not warn.
- `{% navbar %}` without a config renders the brand from `INSIGHT_UI["brand"]`
  and no links. That is additive. An explicit `NavbarConfig` is rendered as
  given.
- Default HTMX script URLs in `base.html` are the same jsDelivr URLs as
  v1.15.1, now loaded by `{% insight_htmx_scripts %}` from `INSIGHT_UI["htmx"]`.
  Set `INSIGHT_UI["htmx"]["src"]` to `""` when the host loads HTMX itself.
  The keys are `src`, `integrity`, `ws_src` and `ws_integrity`.
- No file under `insight_ui/static/insight_ui/` was renamed.
  `js/insight-ui-badge-list.js` is new and imported by `insight-ui-init.js`.
  Tracked `*.min.css` and `*.min.js` files were absent in v1.15.1 and are
  absent here. [#749](https://github.com/alpininsight/insight-ui/pull/749)
  restored the CI check that keeps them untracked.
  `assets.use_minified` still resolves to the readable package files.
- Tailwind utilities are generated from the package sources. A class that
  appears only in a host template is not in `tailwind.css`. That was already
  the case. Host utilities belong in the host build.
- `{% geo_map %}` keeps the element id `map` and the screen-reader list id
  `map-locations-list` when `tag_id` is not set. Tiles now come from
  `tile.openstreetmap.org` without the a/b/c subdomains and go up to zoom
  level 19. Marker titles, descriptions and layer names are shown as text, so
  HTML in them is no longer rendered.
- Bar and line charts render titles, series names and axis labels as given;
  quotes in them no longer break the chart.
- Context processors, `get_config()` and the public asset URL helper are
  unchanged apart from the new `INSIGHT_UI` keys above and `tooltip_show_delay`.
  With `assets.cdn_enabled`, a stylesheet set in `INSIGHT_UI["stylesheet"]`
  is now served from the host's staticfiles, whatever its path; only the
  unset default comes from the CDN. Before, it pointed at the package CDN,
  where it never existed.
- `INSIGHT_UI["use_tailwind_cli"]` is gone. It never took effect: the template
  it included only loaded the `tailwind_cli` tag library, which does not reach
  `base.html`. Running `manage.py tailwind runserver` needs only
  `django_tailwind_cli` in `INSTALLED_APPS`; load its output through
  `INSIGHT_UI["stylesheet"]`. Delete the key; a leftover one is ignored.
- `shadow-insight-*` classes render the same shadows. They now read the
  `--shadow-insight-*` variables at runtime, so a theme stylesheet can change
  them, and they set `box-shadow` on their own: the shadow color modifier
  (`shadow-insight-raised/50`, `shadow-red-500` on the same element) no longer
  applies, and a `ring-*` on the same element replaces the shadow while it
  shows. Inputs and the linked corner ribbon show focus with an outline
  instead of a ring, which also stays visible in forced colors mode.

Other additions you can adopt without a rename: `INSIGHT_UI["theme_stylesheet"]`
for brand tokens without a Tailwind build (see
[theming a host](design-system.md#theming-a-host)), `download` on link buttons
(`True` or an empty string uses the default filename; a string suggests one), `heading_level`,
`BadgeListConfig`, `MessageDialogConfig`, `GeoMapMarkerConfig`, `tag_id` on
`geo_map` for several maps on one page, `INSIGHT_UI["map_tiles"]`, `data_attrs` on form fields,
`required` on checkbox and toggle, removable badges,
`LegalNoticeConfig.holder_url` / `holder_logo`, the `method`, `target`,
`swap` and `global_indicator` overrides of `{% htmx_attributes %}` for host
markup that fixes those values itself, and
`{% sidebar width="fit" %}` with `min_width` / `max_width` (`narrow`,
`normal`, `wide`; the upper limit defaults to `wide`). The sidebar content
column now fills the sidebar height, so `mt-auto` moves an element to the
bottom.

## Release scope

[#744](https://github.com/alpininsight/insight-ui/pull/744) is merged into this
development line. Outline hover and active ink use the shared on-action token;
the removed host `.btn-outline-<family>` rules no longer apply. Review custom
outline styles against `docs/outline-ink-contract.md`.

This guide describes the source snapshot that contains it. Open pull requests
are not part of that snapshot. Freeze an exact reviewed commit for RC1; changes
merged later can be evaluated for RC2 without changing the published RC1.

[#739](https://github.com/alpininsight/insight-ui/pull/739) and
[#740](https://github.com/alpininsight/insight-ui/pull/740) are a 1.15
maintenance path. They are not part of this 2.0 line.
