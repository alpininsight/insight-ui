# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Keep contributor checks independent of private infrastructure and credentials."""

import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml
from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = ROOT / ".github/workflows"
ARTIFACT_RETENTION_DAYS = 7
RUFF_HOOK = "https://github.com/astral-sh/ruff-pre-commit"
PYUPGRADE_HOOK = "https://github.com/asottile/pyupgrade"
DJANGO_UPGRADE_HOOK = "https://github.com/adamchainz/django-upgrade"
pytestmark = pytest.mark.skipif(not (ROOT / ".git").exists(), reason="Workflow policy applies to source checkouts.")


def _workflows(directory: Path = WORKFLOWS) -> dict[str, dict]:
    """Read safe YAML and normalize the YAML 1.1 interpretation of 'on'.

    Args:
        directory: The directory with the workflow files.

    Returns:
        Each workflow by file name, with its triggers under the key on.

    """
    workflows = {}
    for path in sorted((*directory.glob("*.yml"), *directory.glob("*.yaml"))):
        workflow = yaml.safe_load(path.read_text())
        if True in workflow:
            workflow["on"] = workflow.pop(True)
        workflows[path.name] = workflow
    return workflows


def _pyproject() -> dict:
    """Read the project configuration.

    Returns:
        The parsed pyproject.toml.

    """
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def _hook(repository: str) -> dict:
    """Return the one pre-commit entry for a hook repository.

    The unpacking fails if the repository is missing or listed more than once.

    Args:
        repository: The URL of the hook repository.

    Returns:
        The entry of that repository in .pre-commit-config.yaml.

    """
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    entries: list[dict] = [repo for repo in config["repos"] if repo["repo"] == repository]
    (entry,) = entries
    return entry


def _requirement(values: list[str], name: str) -> Requirement:
    """Return the requirement for one distribution from a list of requirement strings.

    Args:
        values: Requirement strings, e.g. a dependency group of pyproject.toml.
        name: The distribution to look for.

    Returns:
        The first requirement for that distribution.

    """
    return next(requirement for requirement in map(Requirement, values) if requirement.name == name)


def _series(version: str) -> tuple[int, int]:
    """Reduce a version to its feature series, e.g. 5.2.17 to (5, 2).

    Args:
        version: A version with at least a major and a minor part.

    Returns:
        The major and minor version.

    """
    major, minor = version.split(".")[:2]
    return int(major), int(minor)


def _assert_public_workflows(directory: Path) -> None:
    """Publication-only files must obey the same boundary as PR workflows.

    Args:
        directory: The directory with the workflow files.

    """
    for name, workflow in _workflows(directory).items():
        source = (directory / name).read_text()
        assert ".github-private/" not in source, f"{name}: private workflows cannot be called from a public repo"
        assert "secrets." not in source, f"{name}: keep publication credentials private"
        assert "secrets:" not in source, f"{name}: keep publication credentials private"
        assert "pull_request_target" not in workflow["on"], f"{name}: do not run contributor code with write access"


def test_all_workflows_have_no_private_access() -> None:
    """Check every workflow even when GitHub would only parse it after merge."""
    _assert_public_workflows(WORKFLOWS)


@pytest.mark.parametrize("event", ["push", "workflow_dispatch", "schedule", "workflow_call"])
@pytest.mark.parametrize("suffix", ["yml", "yaml"])
def test_private_workflow_guard_covers_non_pr_triggers(tmp_path: Path, event: str, suffix: str) -> None:
    """Reproduce the main-only startup failure that used to escape green PR CI.

    Args:
        tmp_path: Directory for the workflow.
        event: The trigger of the workflow.
        suffix: The file extension of the workflow.

    """
    path = tmp_path / f"release.{suffix}"
    path.write_text(
        yaml.safe_dump(
            {
                "on": {event: {}},
                "jobs": {
                    "release": {
                        "uses": "alpininsight/.github-private/.github/workflows/reusable-release.yml@main",
                    }
                },
            }
        )
    )
    with pytest.raises(AssertionError, match="private workflows cannot be called"):
        _assert_public_workflows(tmp_path)


def test_private_workflow_guard_accepts_public_builds(tmp_path: Path) -> None:
    """Public-only push and manual checks remain supported.

    Args:
        tmp_path: Directory for the workflow.

    """
    (tmp_path / "build.yml").write_text('"on": {push: {}, workflow_dispatch: {}}\njobs: {}\n')
    _assert_public_workflows(tmp_path)


def test_pull_request_workflows_have_no_private_access() -> None:
    """Fork contributions must run without private reusable workflows or secrets."""
    pull_requests = {
        name: workflow
        for name, workflow in _workflows().items()
        if any(event.startswith("pull_request") for event in workflow.get("on", {}))
    }
    assert set(pull_requests) == {"feature-ci.yml", "pr-branch-guard.yml"}, (
        "Contributor CI and the local metadata-only PR policy own these checks. "
        "Do not add private organization callers to public contributor workflows."
    )
    for name, workflow in pull_requests.items():
        source = (WORKFLOWS / name).read_text()
        assert "pull_request_target" not in workflow["on"]
        assert ".github-private/" not in source
        assert "secrets." not in source
        assert "secrets:" not in source
        assert "write" not in workflow["permissions"].values()
        for job in workflow["jobs"].values():
            assert job["runs-on"] == "ubuntu-latest"
            assert "uses" not in job
            assert "write" not in job.get("permissions", {}).values()
            for step in job.get("steps", []):
                if "uses" in step:
                    assert re.fullmatch(r"(?:actions|astral-sh)/[a-z-]+@[a-f0-9]{40}", step["uses"])
                if step.get("uses", "").startswith("actions/checkout@"):
                    assert step["with"]["persist-credentials"] is False


def test_title_policy_is_already_local_and_metadata_only() -> None:
    """Removing a duplicate private title caller must not remove title validation."""
    workflow = _workflows()["pr-branch-guard.yml"]
    assert workflow["permissions"] == {"contents": "read", "pull-requests": "read"}
    assert "edited" in workflow["on"]["pull_request"]["types"]
    steps = workflow["jobs"]["branch-policy"]["steps"]
    assert len(steps) == 1
    assert re.fullmatch(r"actions/github-script@[a-f0-9]{40}", steps[0]["uses"])
    script = steps[0]["with"]["script"]
    assert "github.rest.pulls.get(" in script
    assert "if (!conventional.test(pr.title))" in script
    assert "core.setFailed('Use a Conventional Commit PR title" in script


def test_quality_gate_preserves_required_checks() -> None:
    """Every executed check gates the PR without renaming protected statuses."""
    workflow = _workflows()["feature-ci.yml"]
    # Retargeting a PR to develop must start its required checks without a new push.
    assert "edited" in workflow["on"]["pull_request"]["types"]
    jobs = workflow["jobs"]
    quality = jobs["quality"]
    assert quality["strategy"]["matrix"]["python"] == ["3.12", "3.13", "3.14"]
    assert quality["name"] == "Python/Django Quality / Quality (Python ${{ matrix.python }})"
    assert jobs["quality_gate"]["name"] == "Python/Django Quality / Quality Gate"
    assert set(jobs["quality_gate"]["needs"]) == set(jobs) - {"quality_gate"}
    assert "always() && !cancelled()" in jobs["quality_gate"]["if"]
    assert 'all(.[]; .result == "success")' in jobs["quality_gate"]["steps"][0]["run"]
    for job in jobs.values():
        assert job.get("continue-on-error", False) is False
        assert all(step.get("continue-on-error", False) is False for step in job["steps"])
    policy = _workflows()["pr-branch-guard.yml"]["jobs"]["branch-policy"]
    assert policy["name"] == "branch-policy / Repository Policy"


def test_stylesheet_check_rebuilds_like_contributors_do() -> None:
    """CI rebuilds tailwind.css with the contributor command and fails on any difference."""
    steps = _workflows()["feature-ci.yml"]["jobs"]["stylesheet"]["steps"]
    build = next(step for step in steps if "tailwind build" in step.get("run", ""))
    check = next(step for step in steps if "git diff --exit-code" in step.get("run", ""))
    contributor_build = json.loads((ROOT / "package.json").read_text())["scripts"]["build:tailwind"]

    assert f"DJANGO_SETTINGS_MODULE={build['env']['DJANGO_SETTINGS_MODULE']}" in contributor_build
    assert build["run"].split("python ", 1)[1] in contributor_build
    assert "insight_ui/static/insight_ui/css/tailwind.css" in check["run"]


def test_artifacts_are_uploaded_only_after_installation_smoke() -> None:
    """Package evidence must be tested, short-lived, and never implicitly published."""
    steps = _workflows()["feature-ci.yml"]["jobs"]["distribution"]["steps"]
    smoke = next(index for index, step in enumerate(steps) if "scripts/smoke_distribution.py" in step.get("run", ""))
    upload = next(
        index for index, step in enumerate(steps) if step.get("uses", "").startswith("actions/upload-artifact@")
    )
    assert smoke < upload
    assert steps[upload]["with"]["retention-days"] == ARTIFACT_RETENTION_DAYS
    assert steps[upload]["with"]["if-no-files-found"] == "error"
    assert "publish" not in "\n".join(step.get("run", "") for step in steps)


def test_browser_acceptance_uses_a_matching_digest_pinned_image() -> None:
    """Use the image's browsers with the matching Playwright package, without downloading a browser in CI."""
    job = _workflows()["feature-ci.yml"]["jobs"]["browser"]
    container = job["container"]
    image = re.fullmatch(
        r"mcr\.microsoft\.com/playwright/python:v(\d+\.\d+\.\d+)-noble@sha256:[a-f0-9]{64}",
        container["image"],
    )
    assert image is not None, "Pin the official Playwright image by version and digest"
    assert container["options"] == "--init --ipc=host"
    groups = tomllib.loads((ROOT / "pyproject.toml").read_text())["dependency-groups"]
    assert groups["browser"] == [f"playwright=={image.group(1)}"], "Pin the browser group to the image version"
    commands = [step["run"] for step in job["steps"] if "run" in step]
    assert "uv sync --locked --all-groups" in commands
    assert not any("playwright install" in command for command in commands)
    for module in ("button_download_smoke", "outline_ink_smoke"):
        assert f"uv run --no-sync python -m tests.browser.{module}" in commands


def test_locked_dependencies_require_only_public_indexes() -> None:
    """Contributor setup must not start depending on a private Git or package host."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert not project.get("tool", {}).get("uv", {}).get("sources")
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    for package in lock["package"]:
        assert package["source"] in ({"registry": "https://pypi.org/simple"}, {"editable": "."})


def test_declared_django_series_are_exercised_by_ci() -> None:
    """The public support metadata and tested Django series must stay aligned."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    declared = {
        value.removeprefix("Framework :: Django :: ")
        for value in project["classifiers"]
        if value.startswith("Framework :: Django :: ")
    }
    source = (WORKFLOWS / "feature-ci.yml").read_text()
    assert declared == set(re.findall(r"'django~=([0-9]+\.[0-9]+)\.0'", source))


def test_ruff_hook_matches_the_locked_lint_tool() -> None:
    """The pre-commit hook and the CI lint step run the same Ruff, so their findings cannot differ."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    locked = next(package["version"] for package in lock["package"] if package["name"] == "ruff")

    assert _hook(RUFF_HOOK)["rev"] == f"v{locked}"
    assert f"ruff=={locked}" in _pyproject()["dependency-groups"]["dev"]


def test_oldest_supported_python_is_the_target_of_every_tool() -> None:
    """Lint, type check and syntax upgrades must not assume a newer Python than the package supports."""
    project = _pyproject()
    prefix = "Programming Language :: Python :: "
    declared = {
        value.removeprefix(prefix)
        for value in project["project"]["classifiers"]
        if re.fullmatch(rf"{re.escape(prefix)}\d+\.\d+", value)
    }
    oldest = min(declared, key=_series)
    major, minor = _series(oldest)

    assert project["project"]["requires-python"] == f">={oldest}"
    assert project["tool"]["ruff"]["target-version"] == f"py{major}{minor}"
    assert project["tool"]["mypy"]["python_version"] == oldest
    assert f"--py{major}{minor}-plus" in _hook(PYUPGRADE_HOOK)["hooks"][0]["args"]
    assert set(_workflows()["feature-ci.yml"]["jobs"]["quality"]["strategy"]["matrix"]["python"]) == declared
    assert (ROOT / ".python-version").read_text(encoding="utf-8").strip() in declared


def test_oldest_supported_django_is_the_target_of_every_tool() -> None:
    """django-upgrade must not rewrite code to APIs that the oldest supported Django lacks."""
    project = _pyproject()
    django = _requirement(project["project"]["dependencies"], "django")
    floor = next(spec.version for spec in django.specifier if spec.operator == ">=")
    prefix = "Framework :: Django :: "
    declared = {value.removeprefix(prefix) for value in project["project"]["classifiers"] if value.startswith(prefix)}
    oldest = min(declared, key=_series)
    args = _hook(DJANGO_UPGRADE_HOOK)["hooks"][0]["args"]

    assert _series(floor) == _series(oldest)
    assert args[args.index("--target-version") + 1] == oldest


def test_build_requirements_use_supported_and_tested_versions() -> None:
    """The i18n build hook runs Django and Babel: a supported Django, and the Babel its tests run with."""
    project = _pyproject()
    build = project["build-system"]["requires"]
    (django_pin,) = _requirement(build, "django").specifier

    assert django_pin.operator == "=="
    assert _requirement(project["project"]["dependencies"], "django").specifier.contains(django_pin.version)
    babel = _requirement(project["dependency-groups"]["pytest"], "babel")
    assert _requirement(build, "babel").specifier == babel.specifier


def test_python_publication_has_only_the_central_owner() -> None:
    """The retired token publisher must not compete with the approval-gated one."""
    assert not (WORKFLOWS / "main-publish-pypi.yml").exists()
    for path in (*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")):
        source = path.read_text()
        assert "PYPI_API_TOKEN" not in source
        assert "pypa/gh-action-pypi-publish@" not in source
        assert re.search(r"\b(?:uv|twine)\s+(?:publish|upload)\b", source) is None
