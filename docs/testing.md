<!--
SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
SPDX-License-Identifier: AGPL-3.0-only
-->

# Testing The Package

Run these commands from an Insight UI source checkout. Use
[CONTRIBUTING.md](../CONTRIBUTING.md) for setup and generation. No private
documentation application, credentials or running deployment is needed.

## Focused Checks

| Change | Check |
| --- | --- |
| Config/tag/template | Python tests under [tests/insight_ui/](../tests/insight_ui/); render real tags. |
| Browser behavior | [Vitest/jsdom](../tests/js/); events, focus, state, repeated initialization and cleanup. |
| Generated component | Add a Python render test and, for JavaScript, lifecycle/interaction tests. |
| Tokens/assets | Tailwind build, semantic-token check, readable and minified asset checks. |
| Public guides | Link, token, example-rendering and package-boundary regression tests. |
| Packaging | Build wheel/sdist, check their metadata against `pyproject.toml`, and inspect archive boundaries. |

```bash
uv run pytest tests/insight_ui/unit/components/test_button.py
npx --no-install vitest run tests/js/tabs.test.js
uv run pytest tests/insight_ui/unit/test_contributor_docs.py
```

### Bug Fixes And Regression Evidence

Every behavior-changing bug fix must include a regression test for the reported
failure. Reproduce it through the public contract, confirm that the test fails
with the faulty behavior and passes with the correction, and record that evidence
in the PR. If an existing test already detects the failure, name the test and
show its result instead of adding a duplicate.

Choose the layer that exposes the defect: a rendered component, a JavaScript
interaction, an installed wheel/sdist, or a real browser using the shipped CSS.
Use a meaningful negative case; an assertion that merely repeats the new code
does not show that the reported failure is prevented. Do not skip a failing
regression or weaken its assertion to obtain green CI.

Editorial-only changes need no artificial behavior test. Explain that scope in
the PR and run the relevant documentation checks. After each merge, review the
final CI and follow-up comments, record any missed defect or process gap in the
PR, and state a concrete prevention measure. Carry recurring lessons into these
contributor guides or the relevant tests.

### What To Assert

Test the public contract: parameter names and accepted values, rendered content,
accessibility attributes, data attributes that drive behavior, and state changes.

- Classes are fine to assert when a public parameter maps to them with fixed
  values, for example `{% sidebar width="narrow" %}` renders `w-56`. The value is
  the API and the class is its documented effect. The same holds for semantic
  component classes, theme classes and state classes that JavaScript relies on.
- Do not assert incidental styling that no parameter controls, such as `flex` or
  `gap-2` in a template.
- Do not write tests that only record a refactoring, for example that a new token
  or class is present and the old one is gone. They document the diff instead of
  testing behavior; the migration guide covers renames.
- Do not test internal names: template variables, private helpers, local names.

Native link downloads also have a real-browser check, not a jsdom substitute:

```bash
uv run --group browser python -m playwright install chromium
uv run --group browser python -m tests.browser.button_download_smoke
```

It renders the public tag, serves a local SVG and downloads it using Enter
with page JavaScript disabled. Default, empty and suggested filenames and file
bytes are checked. Contributor CI runs it in the required browser job;
Playwright remains a test-only tool, not a package runtime dependency.

The [existing button tests](../tests/insight_ui/unit/components/test_button.py)
and [tabs tests](../tests/js/tabs.test.js) are working examples. Test the public
contract rather than copying assertions from a different component blindly.

## Before Opening A PR

```bash
uv sync --frozen --all-groups
npm ci
uv run ruff check --no-fix
uv run ruff format --check
uv run mypy
uv run pre-commit run pydoclint --all-files
uv run python -m django check --settings=tests.settings
uv run pytest
npm test
npm run build:static-all
npm run verify:static-build
uv build
uv run python scripts/check_distribution.py
uv run --no-project python scripts/smoke_distribution.py
git diff --check
```

The minimal host is [tests/settings.py](../tests/settings.py), not a removed
Docs `core.settings`. Package Python tests and all Vitest behavior tests stay
here. Do not replace a failing required check with a skipped test or an ignored
shell exit code. Report commands, versions and known limits in the PR.

The generated `insight_ui/static/insight_ui/css/tailwind.css` is committed. CI
rebuilds it and fails on a difference, so rebuild and commit it whenever a
template, Config, script or template tag gains a new utility class. After
renaming a CSS class, also update `requiredPatterns` in
[build-static-assets.mjs](../scripts/build-static-assets.mjs) and the
[CDN manifest](../insight_ui/cdn_manifest.json) where they list it, then run
`npm run verify:static-build`.

Use `uv run pytest --cov=insight_ui --cov-report=term-missing` and
`npm run test:coverage` to inspect coverage; a percentage is not proof that the
important behavior is tested. Do not introduce an arbitrary coverage promise.

## Contributor CI

Pull requests run the same public package checks on disposable GitHub-hosted
runners. Fork contributors need no organization token, SSH key, private
documentation checkout, CDN account or running cluster.

| Check | Evidence |
| --- | --- |
| Python 3.12, 3.13 and 3.14 | Locked dependencies, exported requirements, lint, formatting, Django system checks and package tests against Django 5.2, 6.0 and 6.1. |
| JavaScript and static assets | Vitest/jsdom behavior tests and the package's existing static-build verification. No CDN upload. |
| Contributor hygiene | The repository's public pre-commit hooks, mypy and pydoclint included, with secret scanning performed once separately. |
| Wheel and sdist | Both archives are inspected, installed separately outside the checkout, then checked for button and full-page rendering with strict manifest staticfiles. |
| PR metadata | Conventional Commit title and branch routing, using read-only GitHub access and no source checkout. |

The required quality gate fails if any package check fails or is skipped. It
retains the existing protected status names. PR title validation reads the
current title from GitHub, including when an older run is retried.

The [local PR policy](../.github/workflows/pr-branch-guard.yml) already owns
title validation. Do not add the private organization PR-title caller alongside
it: that would duplicate the check and require private workflow access and write
permissions from contributors. A failure of
`test_pull_request_workflows_have_no_private_access` in every Python matrix leg
is a workflow-boundary failure, not evidence of a Python/Django runtime defect.
Keep that guard enabled and fix the caller, not the supported Python versions.

The tested wheel and sdist are downloadable from the run as
`package-dist-<commit SHA>` for seven days. These are CI artifacts, not a PyPI
release or an internal storage boundary: artifacts follow the repository's
visibility. A private reference application must keep its own integration-test
results in its private repository; these package artifacts contain no such
evidence.

The [contributor workflow](../.github/workflows/feature-ci.yml) is deliberately
self-contained so it also works in public forks. Organization-specific release,
CDN publication and application evidence are separate from contributor tests.
Python uploads use only the central, approval-gated publisher. The old
source-repository token publisher has been retired; release/tag and CDN
workflows are separate and remain in place. Passing Contributor CI does not
authorize a package publication or a repository visibility change. See
[Releases and consumer upgrades](releases.md).

### Release Regression Lessons

A component-only smoke and copying static files can pass while a complete page
fails in production. The installed-package probe therefore renders the default
base page after `collectstatic`, with `DEBUG=False` and strict
`ManifestStaticFilesStorage`, without an icon-path workaround. Preserve the
tests for a nonempty fallback title, escaped host titles and template overrides.

Likewise, successful installation does not prove accurate package metadata.
Check the actual wheel `METADATA` and sdist `PKG-INFO` against the reviewed
project name, Python requirement, classifiers and project URLs. Keep maturity
and supported Django-series tests aligned with the public claims and CI matrix.

## Behavior And Visual Checks

- Test defaults, supported overrides and nested Configs through the actual tag.
- Test missing optional values, long text, escaping and repeated component IDs.
- Cover keyboard/focus/ARIA states as well as pointer interaction.
- Exercise both light and dark, RTL where relevant, and narrow layouts in the
  local component preview after rebuilding assets.
- Compare component-specific runtime behavior before and after your change.
  Vitest/jsdom does not implement browser layout or replace rendered checks.

The separate reference application owns its Playwright/axe and application-level
audit evidence. Package tests protect reusable behavior; neither they nor a
successful screenshot establish WCAG conformance. See [accessibility](accessibility.md).
Commit screenshots only when a guide references them or an actual visual
regression test uses them as a baseline. Keep debugging captures outside Git.

## Documentation And Distribution Boundaries

Public Markdown under `docs/` is allowed in the Git repository. The current wheel
and sdist omit it; the [archive checker](../scripts/check_distribution.py) still
rejects Docs application, enterprise and host-project payloads. It also keeps
`devtools` out of both archives. Contributor-tool tests run in the Git checkout,
not an installed distribution. Do not weaken those gates to restore the
old self-documentation application.

Guide changes should keep relative links, example Configs and token names valid.
Update implementation-linked examples when an API changes rather than preserving
an obsolete command because it once passed CI.

[All package guides](README.md)
