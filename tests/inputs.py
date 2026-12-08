# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Inputs outside the declared types, for the tests of the runtime validation."""

from collections.abc import Callable
from typing import Any


def undeclared(value: object) -> Any:  # noqa: ANN401 - the value deliberately misses the declared type
    """Return a value as a template could pass it, outside the type the field declares.

    Templates are not type checked, so the configs validate their values at runtime. The tests of that
    validation pass such values; this marks each one as deliberate for the type checker.

    Args:
        value: The undeclared value.

    Returns:
        The value, unchanged.

    """
    return value


def unchecked[ResultT](
    build: Callable[..., ResultT],
    *arguments: Any,  # noqa: ANN401 - arguments the type checker must not check
    **fields: Any,  # noqa: ANN401 - fields the type checker must not check
) -> ResultT:
    """Build a config from arguments the type checker cannot check, as a template tag passes them.

    For tests that leave out a required field, pass fields positionally or choose the field at runtime.

    Args:
        build: The config class, or a test helper that builds one.
        *arguments: Positional arguments.
        **fields: The fields, any of them missing or invalid.

    Returns:
        What build returns, if it accepts the arguments.

    """
    return build(*arguments, **fields)
