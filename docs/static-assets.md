<!--
SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
SPDX-License-Identifier: AGPL-3.0-only
-->

# Static Assets

This is the public package asset contract. It explains local development and
generic host settings, not an organization's upload service or deployment.
You do not need private CDN access to develop or use local Insight UI assets.

## Source And Output

| Item | Source / output | Ownership |
| --- | --- | --- |
| Design tokens and component styles | [utils/input.css](../insight_ui/utils/input.css) | Edit this source for shared styling changes. |
| Readable stylesheet | [css/tailwind.css](../insight_ui/static/insight_ui/css/tailwind.css) | Compiled package CSS; shipped in wheel and sdist. |
| Browser modules | [js/](../insight_ui/static/insight_ui/js/) | Readable source modules, including relative imports. |
| Fonts | [font/](../insight_ui/static/insight_ui/font/) | Font files and their license. |
| SVGs and app icons | [svg/](../insight_ui/static/insight_ui/svg/) and [favicon/](../insight_ui/static/insight_ui/favicon/) | Generic package media. |
| Minified CSS/JS | Adjacent `*.min.css` / `*.min.js` | Ignored generated CDN artifacts, not shipped package files. |

## Local Staticfiles Is The Default

In the host application's settings, use Django staticfiles and keep package CDN
delivery disabled:

```python
STATIC_URL = "/static/"
INSIGHT_UI = {
    "assets": {"cdn_enabled": False, "use_minified": False},
    "safari_mask_icon": "insight_ui/svg/insight-ui-logo.svg",
}
```

Use the base template or the `insight_asset` tag for package-owned assets:

```django
{% load insight_assets %}
<link rel="stylesheet" href="{% insight_asset 'insight_ui/css/tailwind.css' %}">
<script type="module" src="{% insight_asset 'insight_ui/js/insight-ui-init.js' %}"></script>
```

Do not add this block again when extending the base template, which already
loads the assets. Ordinary project-owned files should use Django's `static`
tag; the Insight UI helper applies package-specific CDN rules.

Local asset resolution uses readable package files, even when `use_minified`
is true. It does not require Node on the deployed host when using a built wheel.
Run the **host project's** `manage.py collectstatic --noinput` for production and
serve `STATIC_ROOT` through that host's chosen static-file service. `collectstatic`
collects existing files; it neither compiles Tailwind nor publishes to a CDN.
The package itself has no `manage.py`, container, or production static server.

### Host App Icons

Provide a host-owned manifest and icons when branding an application. For
example, add these paths to the host's existing `INSIGHT_UI` mapping:

```python
INSIGHT_UI.update({
    "webmanifest": "myapp/favicon/site.webmanifest",
    "apple_touch_icon": "myapp/favicon/apple-touch-icon.png",
})
```

Supply the actual files under the host app's `static/myapp/favicon/` directory.
The Apple touch icon serves iOS/iPadOS home-screen bookmarks; installable PWAs
use the manifest. Follow the packaged manifest's separate regular and maskable
icon entries and use paths relative to that manifest. Keep meaningful artwork
inside the maskable safe area. These assets describe application identity, not
the navbar's BrandMark Config; see [host branding](getting-started.md#brand-defaults-and-explicit-composition).

## Host Layout Utilities

`css/tailwind.css` is compiled from `input.css`, which scans only the package's
templates, Configs, scripts and template tags (`@source`). Utilities that
appear only in **host** templates are not generated. For example,
`@md:grid-cols-3` exists because a package template uses it, but `md:grid-cols-3`
does not. Only the [guaranteed classes](design-system.md#guaranteed-classes) are
always included. Hosts own their layout CSS:

- For a few rules, add a host stylesheet in the base template's `extra_head` block.
- For Tailwind in host templates, run a host Tailwind build that scans your
  templates *and* the installed `insight_ui` package. Then point
  `INSIGHT_UI["stylesheet"]` at its output, whichever compiler produced it.
- To change only token values (colors, radii, font), no build is needed; see
  [theming a host](design-system.md#theming-a-host).

With `assets.cdn_enabled`, the main stylesheet comes from the package CDN only
while `INSIGHT_UI["stylesheet"]` is not set. Once you set it, to any path, it
is your own build and is served from your staticfiles, like
`INSIGHT_UI["theme_stylesheet"]`.

Do not edit the generated package CSS in `site-packages`.

## Self-Hosted HTMX

The base template loads HTMX and `htmx-ext-ws` from `INSIGHT_UI["htmx"]`. By
default these are jsdelivr URLs with SRI hashes, and `assets.cdn_enabled` does
not affect them. For offline demos or a `script-src 'self'` policy, serve your
own copies and point the settings at them. Keep or update the integrity hashes,
or set them to `""` to omit SRI:

```python
INSIGHT_UI = {
    "htmx": {
        "src": "/static/vendor/htmx/htmx.min.js",
        "integrity": "",
        "ws_src": "/static/vendor/htmx/ws.js",
        "ws_integrity": "",
    },
}
```

An empty `src` or `ws_src` omits that script, for hosts that already load HTMX
themselves. Insight UI does not ship HTMX in the wheel.

## Build In An Insight UI Source Checkout

Install the development groups with uv, then Node dependencies using `npm ci`.
The [package scripts](../package.json) define these distinct steps:

| Command | What it does |
| --- | --- |
| `npm run build:tailwind` | Compile package sources and `input.css` into readable `tailwind.css`. |
| `npm run build:static` | Minify existing CSS/JS; rewrite relative module imports for minified output. **Does not compile Tailwind.** |
| `npm run build:static-all` | Run both steps in that order. |
| `npm run verify:static-build` | Check generated-file policy and theme synchronization, then validate minification. Not a CDN upload. |

```bash
uv sync --frozen --all-groups
npm ci
npm run build:static-all
npm run verify:static-build
```

Rebuild after modifying tokens, templates, JS or class-generating Python code.
Commit intended changes to tracked readable output, but do not force-add ignored
minified files. Publication automation can rebuild the artifacts; local tests
must still inspect the CSS that the package will actually ship.

### Reproducible Tailwind CLI builds

The source build pins `django-tailwind-cli` exactly in `pyproject.toml` and the
Tailwind CLI version as `TAILWIND_CLI_VERSION` in
[tests/tailwind_settings.py](../tests/tailwind_settings.py). Keep both pins exact:
without an explicit `TAILWIND_CLI_VERSION`, `django-tailwind-cli` uses `"latest"`,
follows the GitHub release redirect and falls back to an older built-in version
when that lookup fails. The current values live only in those two files and in
[the reproducibility test](../tests/insight_ui/unit/test_tailwind_reproducibility.py),
which fails when they drift apart.

`npm run build:tailwind` is the only package entry point that compiles Tailwind;
`npm run build:static-all` includes it. `build:static`, `build:js` and
`verify:static-build` operate on existing generated sources and do not select a
CLI version. Update the compiler pin in the build settings and its regression
test together. When updating the Python wrapper, also change its exact
`pyproject.toml` requirement and run `uv lock --upgrade-package django-tailwind-cli`.
For either update, run the focused reproducibility tests and
`npm run build:static-all`. Inspect the diff of
`insight_ui/static/insight_ui/css/tailwind.css` before committing.

The Tailwind source explicitly scans package templates, configs, JS and tags.
It does not scan this Markdown or the separate documentation application's
templates. Dynamically assembled classes need explicit build coverage.

## Optional Host-Owned CDN

Only enable a CDN when the exact package assets have already been published.
For an **illustrative** published version `1.2.3`:

```python
INSIGHT_UI = {
    "assets": {
        "cdn_enabled": True,
        "use_minified": True,
        "cdn_base_url": "https://cdn.example.com",
        "cdn_prefix": "insight-ui",
        "cdn_version": "1.2.3",
    },
}
```

The resolver produces
`https://cdn.example.com/insight-ui/v1.2.3/css/tailwind.min.css` for the stylesheet.
Bare `X.Y.Z` receives a `v` prefix; an already prefixed version is preserved.
Use the version corresponding to the installed package, not an unrelated newer
asset set. This setting constructs URLs; it does not upload missing files or
prove their availability.

Keep relative JS imports, CSS font URLs and media paths working together. Verify
HTTP status, content types and CORS for cross-origin modules/fonts, including
imports fetched after the entry point. The [package CDN manifest](../insight_ui/cdn_manifest.json)
lists required verification assets, not every file that must be published.
Check browser layout and interactions, not only a HEAD request for one CSS file.

For an immutable production release, verify every required asset and each
enabled conditional asset before switching the runtime:

- Require HTTP 200, the correct content type, and the selected package version.
- Check the stylesheet's `must_contain_selectors` from the manifest as well as
  the JavaScript entry point and its imports. A successfully downloaded but
  incomplete stylesheet can still break the page.
- Serve immutable public release files with the release cache policy, for
  example `Cache-Control: public, max-age=31536000, immutable`. Do not use this
  policy for changing aliases such as `develop` or `latest`.
- Provide CORS for the consuming origin. Public, credential-free package
  modules can use `Access-Control-Allow-Origin: *`; that is not an authorization
  policy for private extension assets.

The version and publish process are host-owned; matching URL strings or a local
build do not prove that a remote publication completed.

Host favicons and logos still need valid Django static paths. The base template
also references external HTMX and optional third-party libraries independently
of package CDN settings. No bucket, credential, tunnel or private publication
procedure is required by this public guide.

[All package guides](README.md) | [Design system](design-system.md)
