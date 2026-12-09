# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Smoke-test every built wheel and sdist: python -I scripts/smoke_distribution.py [dist]."""

import argparse
import importlib
import json
import os
import secrets
import shutil
import subprocess  # nosec B404 - run fixed tools without a shell in disposable environments.
import sys
import tempfile
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parent.parent
REQUIRED_ASSETS = {"insight_ui/css/tailwind.css", "insight_ui/js/insight-ui-init.js"}
PUBLIC_MODULES = ("insight_ui", "django", "markdown", "defusedxml")
STEP_TIMEOUT = 600
urlpatterns: list[object] = []


def find_archives(directory: Path) -> list[Path]:
    """Require both formats and return every exact artifact in stable order.

    Args:
        directory: The build directory that holds the archives.

    Returns:
        The resolved wheel paths, then the resolved sdist paths, each sorted.

    Raises:
        ValueError: If the directory lacks a wheel or an sdist.

    """
    wheels = sorted(path.resolve() for path in directory.glob("*.whl") if path.is_file())
    sdists = sorted(path.resolve() for path in directory.glob("*.tar.gz") if path.is_file())
    if not wheels or not sdists:
        message = f"{directory}: build both wheel and sdist with uv build first."
        raise ValueError(message)
    return [*wheels, *sdists]


def clean_environment(root: Path) -> dict[str, str]:
    """Keep only platform essentials, with disposable config and credential homes.

    Args:
        root: The disposable directory that becomes home, config, cache, credential and temp location.

    Returns:
        The environment variables for the install and probe subprocesses.

    """
    allowed = {"PATH", "SYSTEMROOT", "SystemRoot", "WINDIR", "COMSPEC", "PATHEXT", "LANG", "LC_ALL"}
    environment = {key: value for key, value in os.environ.items() if key in allowed}
    environment.update(
        HOME=str(root),
        USERPROFILE=str(root),
        XDG_CONFIG_HOME=str(root / "config"),
        XDG_DATA_HOME=str(root / "data"),
        XDG_CACHE_HOME=str(root / "cache"),
        APPDATA=str(root / "config"),
        LOCALAPPDATA=str(root / "data"),
        UV_CREDENTIALS_DIR=str(root / "credentials"),
        NETRC=str(root / ".netrc"),
        TMPDIR=str(root),
        TMP=str(root),
        TEMP=str(root),
    )
    return environment


def require_origin(path: Path, root: Path) -> None:
    """Reject imports and assets resolved outside the disposable installation.

    Args:
        path: The module file or asset to check; symlinks are resolved.
        root: The directory the path must resolve into.

    Raises:
        RuntimeError: If the path resolves outside root.

    """
    if not path.resolve().is_relative_to(root.resolve()):
        message = f"Unexpected origin outside {root}: {path}"
        raise RuntimeError(message)


def check_imports(environment: Path) -> Path:
    """Check dependencies and all loaded package submodules, including symlinks.

    Args:
        environment: The disposable virtual environment the modules must come from.

    Returns:
        The directory of the installed insight_ui package.

    Raises:
        RuntimeError: If insight_ui was imported without a file location.

    """
    for name in PUBLIC_MODULES:
        importlib.import_module(name)
    for name, module in tuple(sys.modules.items()):
        if name.split(".")[0] in PUBLIC_MODULES and (file := getattr(module, "__file__", None)):
            require_origin(Path(file), environment)
    package_file = sys.modules["insight_ui"].__file__
    if package_file is None:
        message = "insight_ui was imported without a file location."
        raise RuntimeError(message)
    return Path(package_file).resolve().parent


def check_component() -> None:
    """Render the public button tag with the package's host configuration API.

    Raises:
        RuntimeError: If the rendered button lacks its expected markup.

    """
    from django.template import Context, Template  # noqa: PLC0415
    from insight_ui.config import get_config  # noqa: PLC0415

    rendered = Template(
        '{% load insight_tags %}{% button label="Distribution smoke" color="primary" tag_id="distribution-smoke" %}'
    ).render(Context(get_config()))
    expected = ("<button", 'id="distribution-smoke"', "btn-primary", "Distribution smoke", "</button>")
    if not all(fragment in rendered for fragment in expected):
        message = "Public button component did not render the expected markup."
        raise RuntimeError(message)


def check_assets(package: Path, destination: Path) -> None:
    """Discover installed core assets and compare every collected file's content.

    Args:
        package: The directory of the installed insight_ui package.
        destination: The STATIC_ROOT that collectstatic writes to.

    Raises:
        RuntimeError: If a core asset is missing, static discovery selects another file, or collectstatic changes one.

    """
    from django.contrib.staticfiles import finders  # noqa: PLC0415
    from django.core.management import call_command  # noqa: PLC0415

    static = package / "static"
    assets = {path.relative_to(static).as_posix(): path for path in static.rglob("*") if path.is_file()}
    missing = REQUIRED_ASSETS - assets.keys()
    if missing:
        message = f"Installed package is missing core static assets: {sorted(missing)}"
        raise RuntimeError(message)
    for name, path in assets.items():
        require_origin(path, static)
        discovered = finders.find(name)
        if not discovered or Path(discovered).resolve() != path.resolve():
            message = f"Static discovery did not select the installed asset: {name}"
            raise RuntimeError(message)
    call_command("collectstatic", interactive=False, verbosity=0)
    for name, path in assets.items():
        collected = destination / name
        require_origin(collected, destination)
        if not collected.is_file() or collected.read_bytes() != path.read_bytes():
            message = f"collectstatic did not preserve the installed asset: {name}"
            raise RuntimeError(message)


def check_base_page() -> None:
    """Render the complete default page after strict manifest collection.

    Raises:
        RuntimeError: If the page lacks its doctype or default title.

    """
    from django.template.loader import render_to_string  # noqa: PLC0415
    from insight_ui.config import get_config  # noqa: PLC0415

    rendered = render_to_string("insight_ui/base.html", get_config())
    if "<!DOCTYPE html>" not in rendered or "<title>Django-Insight-UI</title>" not in rendered:
        message = "Default base page did not render its document and title."
        raise RuntimeError(message)


def check_translations(package: Path) -> None:
    """Require app-local DE/EN SSR and the JS catalog in the installed artifact.

    Args:
        package: The directory of the installed insight_ui package, which must hold the catalogs.

    Raises:
        RuntimeError: If a catalog leaves a text untranslated or a rendered text or the JS catalog entry is missing.

    """
    import gettext  # noqa: PLC0415

    from django.http import HttpResponse  # noqa: PLC0415
    from django.template import Context, Template  # noqa: PLC0415
    from django.template.loader import render_to_string  # noqa: PLC0415
    from django.test import RequestFactory  # noqa: PLC0415
    from django.utils.translation import override  # noqa: PLC0415
    from django.views.i18n import JavaScriptCatalog  # noqa: PLC0415
    from insight_ui.config import get_config  # noqa: PLC0415
    from insight_ui.configs import (  # noqa: PLC0415
        FooterConfig,
        FooterContactConfig,
        LegalNoticeConfig,
        NavbarConfig,
        SearchBarConfig,
    )

    # Source texts of the rendered shell; the expected German comes from the installed catalog, so the smoke checks
    # that the artifact ships and activates its catalogs, not the wording.
    messages = (
        "Contact",
        "Imprint",
        "Privacy",
        "Do you have any questions or feedback?",
        "All rights reserved.",
        "Main navigation",
        "Side navigation",
        "Search results",
        "No results found",
        "Toggle theme",
        "Open menu",
        "Close",
    )
    skip_link = "Jump to main content"
    installed = {}
    for domain in ("django", "djangojs"):
        catalog = package / f"locale/de/LC_MESSAGES/{domain}.mo"
        require_origin(catalog, package)
        with catalog.open("rb") as stream:
            installed[domain] = gettext.GNUTranslations(stream)
    german = {message: installed["django"].gettext(message) for message in (*messages, skip_link)}
    copy = installed["djangojs"].gettext("Copy")
    untranslated = [message for message, text in {**german, "Copy": copy}.items() if text == message]
    if untranslated:
        message = f"Installed German catalogs do not translate: {untranslated}"
        raise RuntimeError(message)
    context = {
        **get_config(),
        "footer": FooterConfig(
            contact=FooterContactConfig(email="team@example.com", imprint_url="/imprint/", privacy_url="/privacy/"),
            legal=LegalNoticeConfig(year=2026, holder="Example"),
        ),
        "navbar": NavbarConfig(show_theme_toggle=True, hide_login=True),
        "search": SearchBarConfig(enable_search=True),
    }
    template = Template(
        "{% load insight_tags layout_tags %}{% navbar config=navbar %}{% footer config=footer %}"
        "{% search_bar config=search %}{% sidebar static=False %}Contents{% endsidebar %}"
        '{% modal id="i18n-smoke" title="Example" %}Content{% endmodal %}'
    )
    for language in ("de", "en"):
        with override(language):
            rendered = template.render(Context(context))
            base = render_to_string("insight_ui/base.html", get_config())
            response = JavaScriptCatalog.as_view(packages=["insight_ui"])(RequestFactory().get("/jsi18n/"))
        expected = [german[source] if language == "de" else source for source in messages]
        skip = german[skip_link] if language == "de" else skip_link
        if not all(text in rendered for text in expected) or skip not in base:
            message = f"Installed app-local {language} shell translations are incomplete."
            raise RuntimeError(message)
        # Django serializes the JavaScript catalog with json.dumps, so the entry is built the same way.
        if language == "de" and (
            not isinstance(response, HttpResponse) or f'"Copy": {json.dumps(copy)}' not in response.content.decode()
        ):
            message = "Installed German JavaScript catalog is missing."
            raise RuntimeError(message)


def probe(environment: Path) -> None:
    """Run a minimal, local-only Django host inside the artifact's environment.

    Args:
        environment: The virtual environment the artifact is installed in.

    Raises:
        RuntimeError: If the probe does not run isolated in that environment or runs inside the source checkout.

    """
    if not sys.flags.isolated or Path(sys.prefix).resolve() != environment.resolve() or sys.prefix == sys.base_prefix:
        message = "The runtime probe requires its own virtual environment and Python -I."
        raise RuntimeError(message)
    if Path.cwd().resolve().is_relative_to(SOURCE_ROOT):
        message = "The runtime probe must run outside the source checkout."
        raise RuntimeError(message)
    package = check_imports(environment)

    import django  # noqa: PLC0415
    from django.conf import settings  # noqa: PLC0415
    from django.core.management import call_command  # noqa: PLC0415

    static_root = Path.cwd() / "collected-static"
    settings.configure(
        SECRET_KEY=secrets.token_urlsafe(32),
        DEBUG=False,
        INSTALLED_APPS=["django.contrib.staticfiles", "insight_ui"],
        ROOT_URLCONF=__name__,
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
        TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}],
        STATIC_URL="/static/",
        STATIC_ROOT=static_root,
        STATICFILES_FINDERS=["django.contrib.staticfiles.finders.AppDirectoriesFinder"],
        STORAGES={
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"},
        },
        INSIGHT_UI={"assets": {"cdn_enabled": False, "use_minified": False}},
        DEFAULT_AUTO_FIELD="django.db.models.BigAutoField",
        LANGUAGE_CODE="en",
        LANGUAGES=[("en", "English"), ("de", "Deutsch")],
        USE_I18N=True,
        LOCALE_PATHS=[],
    )
    django.setup()
    call_command("check", verbosity=0, fail_level="WARNING")
    check_component()
    check_assets(package, static_root)
    check_base_page()
    check_translations(package)
    check_imports(environment)
    sys.stdout.write(f"Imports, Django check, button, strict collectstatic and base-page render passed: {package}\n")


def smoke_archive(archive: Path, uv: str) -> None:
    """Install one exact archive, never an editable checkout or index substitute.

    Args:
        archive: The wheel or sdist to install and probe.
        uv: The path of the uv executable.

    Raises:
        RuntimeError: If the temporary directory is inside the checkout or a venv, install or probe step fails.

    """
    with tempfile.TemporaryDirectory(prefix="insight-ui-distribution-") as temporary:
        root = Path(temporary).resolve()
        if root.is_relative_to(SOURCE_ROOT):
            message = "Temporary directory is inside the checkout; set TMPDIR to an external directory."
            raise RuntimeError(message)
        environment = clean_environment(root)
        venv = root / "venv"
        python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        uv_command = [uv, "--no-config", "--no-cache", "--no-python-downloads"]
        commands = [
            [*uv_command, "venv", "--python", sys.executable, str(venv)],
            [
                *uv_command,
                "pip",
                "install",
                "--python",
                str(python),
                "--default-index",
                "https://pypi.org/simple",
                "--keyring-provider",
                "disabled",
                str(archive.resolve()),
            ],
            [str(python), "-I", str(Path(__file__).resolve()), "--probe", str(venv)],
        ]
        for stage, command in zip(("venv", "install", "probe"), commands, strict=True):
            sys.stdout.write(f"{archive.name}: {stage}\n")
            sys.stdout.flush()
            try:
                # Arguments are separate, environment is cleared, and no shell is involved.
                subprocess.run(  # noqa: S603 # nosec B603
                    command, check=True, cwd=root, env=environment, timeout=STEP_TIMEOUT
                )
            except (OSError, subprocess.SubprocessError) as error:
                message = f"{archive.name}: {stage} failed: {error}"
                raise RuntimeError(message) from error


def main(argv: list[str] | None = None) -> int:
    """Smoke all artifacts in a build directory, stopping on the first failure.

    Args:
        argv: The command-line arguments; None reads them from sys.argv.

    Returns:
        The exit code: 0 if every artifact passed, otherwise 1.

    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("dist"))
    parser.add_argument("--probe", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        if args.probe is not None:
            probe(args.probe)
        else:
            archives = find_archives(args.directory)
            uv = shutil.which("uv")
            if uv is None:
                sys.stderr.write("Distribution smoke failed: uv is required on PATH.\n")
                return 1
            for archive in archives:
                smoke_archive(archive, str(Path(uv).resolve()))
    except (ValueError, RuntimeError, OSError) as error:
        sys.stderr.write(f"Distribution smoke failed: {error}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
