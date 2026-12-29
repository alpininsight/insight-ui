# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Check the built public wheel and sdist, not just packaging configuration."""

import sys
import tarfile
import tomllib
import zipfile
from email import policy
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

FORBIDDEN = {
    "core",
    "documentation",
    "enterprise",
    "docs",
    "devtools",
    ".github",
    "Dockerfile",
    "docker",
    "manage.py",
}
DOC_ASSETS = {"insight-ui-demo-container", "insight-ui-demo-sandbox", "insight-ui-mockup-toc"}
METADATA_PATH_DEPTH = 2
REQUIRED = {
    "insight_ui/__init__.py",
    "insight_ui/py.typed",
    "insight_ui/templates/insight_ui/base.html",
    "insight_ui/utils/input.css",
    "insight_ui/static/insight_ui/css/tailwind.css",
    "insight_ui/static/insight_ui/js/insight-ui-init.js",
    "insight_ui/locale/de/LC_MESSAGES/django.po",
    "insight_ui/locale/de/LC_MESSAGES/django.mo",
    "insight_ui/locale/de/LC_MESSAGES/djangojs.po",
    "insight_ui/locale/de/LC_MESSAGES/djangojs.mo",
}
SOURCE_ONLY = {
    "package.json",
    "package-lock.json",
    "tests/__init__.py",
    "tests/settings.py",
    "scripts/hatch_i18n.py",
}


def check_metadata(raw: bytes) -> None:
    """Require built metadata to match the reviewed public project contract.

    Args:
        raw: The METADATA or PKG-INFO file of the archive.

    Raises:
        SystemExit: If a metadata field differs from pyproject.toml or the description differs from the README.

    """
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    metadata = BytesParser(policy=policy.default).parsebytes(raw)
    expected = {
        "Name": [project["name"]],
        "Requires-Python": [project["requires-python"]],
        "Classifier": project["classifiers"],
        "Project-URL": [f"{name}, {url}" for name, url in project["urls"].items()],
        "Description-Content-Type": ["text/markdown"],
    }
    for field, values in expected.items():
        if sorted(metadata.get_all(field, [])) != sorted(values):
            message = f"Built metadata differs from pyproject.toml: {field}"
            raise SystemExit(message)
    description = metadata.get_payload(decode=True)
    readme = (root / project["readme"]).read_text(encoding="utf-8")
    if not isinstance(description, bytes) or description.decode("utf-8").strip() != readme.strip():
        message = "Built metadata Description differs from the reviewed README."
        raise SystemExit(message)


def check_archive(archive: Path) -> None:
    """Fail if app/enterprise files leaked or required public assets are absent.

    Args:
        archive: The wheel or sdist to check.

    Raises:
        SystemExit: If files leaked, required files are missing, or the archive lacks exactly one metadata file.

    """
    is_wheel = archive.suffix == ".whl"
    if is_wheel:
        with zipfile.ZipFile(archive) as wheel:
            members = [PurePosixPath(name) for name in wheel.namelist()]
            names = set(members)
            metadata_files = [
                name
                for name in members
                if len(name.parts) == METADATA_PATH_DEPTH
                and name.parts[0].endswith(".dist-info")
                and name.name == "METADATA"
            ]
            metadata = wheel.read(str(metadata_files[0])) if len(metadata_files) == 1 else None
    else:
        with tarfile.open(archive) as sdist:
            names = {PurePosixPath(*PurePosixPath(name).parts[1:]) for name in sdist.getnames()}
            metadata_members = [
                member
                for member in sdist.getmembers()
                if member.isfile()
                and len(PurePosixPath(member.name).parts) == METADATA_PATH_DEPTH
                and PurePosixPath(member.name).name == "PKG-INFO"
            ]
            stream = sdist.extractfile(metadata_members[0]) if len(metadata_members) == 1 else None
            metadata = stream.read() if stream is not None else None
    leaked = sorted(
        str(name)
        for name in names
        if FORBIDDEN.intersection(name.parts) or any(name.name.startswith(asset) for asset in DOC_ASSETS)
    )
    required = REQUIRED if is_wheel else REQUIRED | SOURCE_ONLY
    missing = sorted(required - {str(name) for name in names})
    if leaked or missing:
        message = f"{archive.name}: unexpected={leaked}; missing={missing}"
        raise SystemExit(message)
    if metadata is None:
        message = f"{archive.name}: require exactly one distribution metadata file"
        raise SystemExit(message)
    check_metadata(metadata)


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    archives = [*root.glob("*.whl"), *root.glob("*.tar.gz")]
    if not any(p.suffix == ".whl" for p in archives) or not any(p.name.endswith(".tar.gz") for p in archives):
        message = "Build both wheel and sdist before checking distribution boundaries."
        raise SystemExit(message)
    for archive in archives:
        check_archive(archive)
