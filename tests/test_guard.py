import logging
from typing import Any

import pytest

from my_mcp import errors, github
from my_mcp.tools._guard import guarded


@guarded
async def _boom() -> dict[str, Any]:
    raise KeyError("secret-shape")


@guarded
async def _gh_error() -> dict[str, Any]:
    raise github.GitHubError(errors.make_error(errors.NOT_FOUND, "nope", False))


@guarded
async def _ok(x: int = 1) -> dict[str, Any]:
    """doc"""
    return {"x": x}


async def test_unexpected_exception_is_logged_and_mapped(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.ERROR):
        result = await _boom()
    assert result["error"]["code"] == errors.UPSTREAM_ERROR
    assert result["error"]["retryable"] is True
    assert "secret-shape" not in str(result)
    assert any("_boom" in r.getMessage() and r.exc_info for r in caplog.records)


async def test_github_error_returned_unlogged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR):
        result = await _gh_error()
    assert result["error"]["code"] == errors.NOT_FOUND
    assert not caplog.records


async def test_wrapper_preserves_metadata() -> None:
    assert _ok.__name__ == "_ok"
    assert _ok.__doc__ == "doc"
    assert await _ok(x=3) == {"x": 3}
