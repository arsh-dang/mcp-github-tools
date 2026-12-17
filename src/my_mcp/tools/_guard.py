"""Shared error guard for tools: GitHubError -> payload, anything else -> logged UPSTREAM_ERROR."""

import functools
import logging
from collections.abc import Awaitable, Callable
from typing import Any, ParamSpec

from my_mcp import errors, github

logger = logging.getLogger(__name__)

P = ParamSpec("P")


def guarded(fn: Callable[P, Awaitable[dict[str, Any]]]) -> Callable[P, Awaitable[dict[str, Any]]]:
    """Wrap an async tool so it never raises. Logs unexpected errors to stderr."""

    @functools.wraps(fn)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> dict[str, Any]:
        try:
            return await fn(*args, **kwargs)
        except github.GitHubError as exc:
            return exc.payload
        except Exception:
            logger.exception("%s failed with an unexpected error", fn.__name__)
            return errors.make_error(
                errors.UPSTREAM_ERROR, "Unexpected error handling response", True
            )

    return wrapper
