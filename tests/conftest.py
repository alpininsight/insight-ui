# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Pytest configuration and fixtures for Insight UI tests."""

import tomllib
from email.message import EmailMessage
from pathlib import Path

import pytest
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from pytest_django.live_server_helper import LiveServer


@pytest.fixture
def distribution_metadata() -> EmailMessage:
    """Create package metadata for the small archive fixtures from the source contract.

    Returns:
        Core metadata like a built archive carries, with the README as description.

    """
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    metadata = EmailMessage()
    metadata["Metadata-Version"] = "2.4"
    metadata["Name"] = project["name"]
    metadata["Version"] = "1.0.0"
    metadata["Requires-Python"] = project["requires-python"]
    for classifier in project["classifiers"]:
        metadata["Classifier"] = classifier
    for name, url in project["urls"].items():
        metadata["Project-URL"] = f"{name}, {url}"
    metadata["Description-Content-Type"] = "text/markdown"
    metadata.set_content((root / project["readme"]).read_text(encoding="utf-8"))
    return metadata


@pytest.fixture(scope="session")
def live_server_class() -> type[StaticLiveServerTestCase]:
    """Use Django's StaticLiveServerTestCase for serving static files.

    Returns:
        The test case class whose live server also serves static files.

    """
    return StaticLiveServerTestCase


@pytest.fixture
def live_server_url(live_server: LiveServer) -> str:
    """Provide the URL of the live server.

    Args:
        live_server: The running live server.

    Returns:
        The base URL of the live server.

    """
    return live_server.url
