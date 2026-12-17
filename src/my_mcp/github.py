"""The only module that talks to the GitHub REST API."""

import os
import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

import httpx

from my_mcp import errors

API_HOST = "api.github.com"
BASE_URL = f"https://{API_HOST}"
TIMEOUT_SECONDS = 10.0
MAX_REDIRECTS = 5
_REDIRECT_STATUSES = frozenset({301, 302, 307, 308})
_OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")


class GitHubError(Exception):
    """Carries a structured error payload. Always caught inside the tool layer."""

    def __init__(self, payload: dict[str, Any]) -> None:
        super().__init__(payload["error"]["code"])
        self.payload = payload


def _invalid(message: str, field: str = "repo") -> GitHubError:
    return GitHubError(errors.make_error(errors.INVALID_INPUT, message, False, field=field))


def parse_repo(raw: str) -> tuple[str, str]:
    """Normalize `owner/name` or a github.com URL to `(owner, name)`."""
    if not isinstance(raw, str):
        raise _invalid("repo must be a string like 'owner/name'")
    text = raw.strip()
    if "://" in text:
        parsed = urlparse(text)
        if parsed.scheme not in ("http", "https") or parsed.hostname != "github.com":
            raise _invalid("Only github.com URLs are supported")
        parts = [p for p in parsed.path.split("/") if p]
    else:
        parts = text.split("/")
        if len(parts) != 2:
            raise _invalid("repo must look like 'owner/name' or a github.com URL")
    if len(parts) < 2:
        raise _invalid("URL must include owner and repository name")
    owner, name = parts[0], parts[1]
    name = name.removesuffix(".git")
    if not _OWNER_RE.match(owner) or not _NAME_RE.match(name) or name in (".", ".."):
        raise _invalid(f"'{owner}/{name}' is not a valid GitHub owner/name")
    return owner, name


def _headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "mcp-github-tools",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _rate_limited(response: httpx.Response) -> GitHubError:
    extra: dict[str, Any] = {}
    reset = response.headers.get("x-ratelimit-reset")
    if reset and reset.isdigit():
        extra["reset_at"] = datetime.fromtimestamp(int(reset), tz=UTC).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
    if not os.environ.get("GITHUB_TOKEN"):
        extra["hint"] = "Set GITHUB_TOKEN to raise the rate limit from 60 to 5000 requests/hour."
    return GitHubError(
        errors.make_error(errors.RATE_LIMITED, "GitHub API rate limit exceeded", True, **extra)
    )


def _map_status(response: httpx.Response) -> GitHubError:
    status = response.status_code
    if status == 429 or (status == 403 and response.headers.get("x-ratelimit-remaining") == "0"):
        return _rate_limited(response)
    if status == 401:
        return GitHubError(
            errors.make_error(errors.AUTH_ERROR, "GitHub rejected the GITHUB_TOKEN", False)
        )
    if status == 403:
        return GitHubError(errors.make_error(errors.FORBIDDEN, "Access forbidden", False))
    if status == 410:
        return GitHubError(
            errors.make_error(
                errors.NOT_FOUND, "Resource gone: issues disabled for this repository", False
            )
        )
    if status == 404:
        return GitHubError(
            errors.make_error(errors.NOT_FOUND, "Repository or resource not found", False)
        )
    return GitHubError(
        errors.make_error(
            errors.UPSTREAM_ERROR,
            f"Unexpected response from GitHub (HTTP {status})",
            status >= 500,
            status=status,
        )
    )


def _bad_redirect(message: str) -> GitHubError:
    return GitHubError(errors.make_error(errors.UPSTREAM_ERROR, message, False))


def _redirect_target(response: httpx.Response) -> httpx.URL:
    """Resolve a redirect, accepting only https://api.github.com so the token never leaves it."""
    location = response.headers.get("location")
    if not location:
        raise _bad_redirect("GitHub sent a redirect without a location")
    target = response.url.join(location)
    if target.scheme != "https" or target.host != API_HOST:
        raise _bad_redirect("Refused redirect away from api.github.com")
    return target


async def get_json(path: str, params: dict[str, Any] | None = None) -> Any:
    """GET a GitHub API path and return decoded JSON, or raise GitHubError."""
    try:
        async with httpx.AsyncClient(
            base_url=BASE_URL,
            headers=_headers(),
            timeout=TIMEOUT_SECONDS,
            follow_redirects=False,
        ) as client:
            response = await client.get(path, params=params)
            for _ in range(MAX_REDIRECTS):
                if response.status_code not in _REDIRECT_STATUSES:
                    break
                response = await client.get(_redirect_target(response))
            else:
                if response.status_code in _REDIRECT_STATUSES:
                    raise _bad_redirect("Too many redirects from GitHub")
    except httpx.TransportError:
        raise GitHubError(
            errors.make_error(errors.NETWORK_ERROR, "Could not reach GitHub", True)
        ) from None
    if response.status_code != 200:
        raise _map_status(response)
    try:
        return response.json()
    except ValueError:
        raise GitHubError(
            errors.make_error(errors.UPSTREAM_ERROR, "GitHub returned an unreadable body", True)
        ) from None
