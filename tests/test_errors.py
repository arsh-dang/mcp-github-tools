"""Error mapping and auth behavior, exercised through repo_stats (shared client)."""

import httpx
import pytest
import respx

from my_mcp.tools import repo_stats as repo_stats_module
from my_mcp.tools.repo_stats import repo_stats

API = "https://api.github.com/repos/octocat/hello-world"
TOKEN = "ghp_supersecret123"


@pytest.fixture(autouse=True)
def _no_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)


@respx.mock
async def test_rate_limited_403_has_reset_and_hint_without_token() -> None:
    respx.get(API).mock(
        return_value=httpx.Response(
            403,
            headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1798800000"},
            json={"message": "API rate limit exceeded"},
        )
    )
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "RATE_LIMITED"
    assert err["retryable"] is True
    assert err["reset_at"] == "2027-01-01T10:40:00Z"
    assert "GITHUB_TOKEN" in err["hint"]


@respx.mock
async def test_rate_limited_with_token_has_no_hint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", TOKEN)
    respx.get(API).mock(
        return_value=httpx.Response(
            403, headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1798800000"}
        )
    )
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "RATE_LIMITED"
    assert "hint" not in err


@respx.mock
async def test_429_rate_limited_retryable() -> None:
    respx.get(API).mock(return_value=httpx.Response(429))
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "RATE_LIMITED"
    assert err["retryable"] is True


@respx.mock
async def test_plain_403_is_forbidden() -> None:
    respx.get(API).mock(return_value=httpx.Response(403, headers={"x-ratelimit-remaining": "42"}))
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "FORBIDDEN"
    assert err["retryable"] is False


@respx.mock
async def test_401_auth_error_single_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", TOKEN)
    route = respx.get(API).mock(return_value=httpx.Response(401))
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "AUTH_ERROR"
    assert err["retryable"] is False
    assert route.call_count == 1
    assert TOKEN not in str(err)


@respx.mock
@pytest.mark.parametrize("exc", [httpx.ConnectTimeout("t"), httpx.ConnectError("c")])
async def test_network_failure_single_request(exc: Exception) -> None:
    route = respx.get(API).mock(side_effect=exc)
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "NETWORK_ERROR"
    assert err["retryable"] is True
    assert route.call_count == 1


@respx.mock
async def test_5xx_upstream_error() -> None:
    respx.get(API).mock(return_value=httpx.Response(502))
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "UPSTREAM_ERROR"
    assert err["retryable"] is True
    assert err["status"] == 502


@respx.mock
async def test_unparseable_body_upstream_error() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, content=b"<html>nope</html>"))
    assert (await repo_stats("octocat/hello-world"))["error"]["code"] == "UPSTREAM_ERROR"


@respx.mock
async def test_missing_fields_upstream_error() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json={"unexpected": True}))
    assert (await repo_stats("octocat/hello-world"))["error"]["code"] == "UPSTREAM_ERROR"


@respx.mock
async def test_token_sent_when_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", TOKEN)
    route = respx.get(API).mock(return_value=httpx.Response(404))
    await repo_stats("octocat/hello-world")
    assert route.calls[0].request.headers["authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_token_absent_when_unset_and_standard_headers() -> None:
    route = respx.get(API).mock(return_value=httpx.Response(404))
    await repo_stats("octocat/hello-world")
    headers = route.calls[0].request.headers
    assert "authorization" not in headers
    assert headers["accept"] == "application/vnd.github+json"
    assert headers["x-github-api-version"] == "2022-11-28"
    assert headers["user-agent"] == "mcp-github-tools"


async def test_unexpected_exception_never_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    async def boom(*_: object, **__: object) -> dict[str, object]:
        raise RuntimeError("kaboom")

    monkeypatch.setattr(repo_stats_module.github, "get_json", boom)
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "UPSTREAM_ERROR"
    assert "kaboom" not in err["message"]


@respx.mock
async def test_redirect_to_other_host_not_followed_and_token_not_sent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", TOKEN)
    evil = respx.get("https://evil.example.com/steal").mock(return_value=httpx.Response(200))
    respx.get(API).mock(
        return_value=httpx.Response(302, headers={"location": "https://evil.example.com/steal"})
    )
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "UPSTREAM_ERROR"
    assert evil.call_count == 0
    assert TOKEN not in str(err)


@respx.mock
async def test_redirect_downgrade_to_http_rejected() -> None:
    respx.get(API).mock(
        return_value=httpx.Response(301, headers={"location": "http://api.github.com/x"})
    )
    assert (await repo_stats("octocat/hello-world"))["error"]["code"] == "UPSTREAM_ERROR"


@respx.mock
async def test_redirect_loop_gives_up() -> None:
    route = respx.get(API).mock(return_value=httpx.Response(301, headers={"location": API}))
    assert (await repo_stats("octocat/hello-world"))["error"]["code"] == "UPSTREAM_ERROR"
    assert route.call_count <= 6


@respx.mock
async def test_relative_redirect_on_api_host_followed() -> None:
    new = "https://api.github.com/repositories/1"
    respx.get(API).mock(return_value=httpx.Response(301, headers={"location": "/repositories/1"}))
    respx.get(new).mock(
        return_value=httpx.Response(
            200,
            json={
                "full_name": "octocat/Hello-World",
                "stargazers_count": 1,
                "forks_count": 1,
                "open_issues_count": 0,
            },
        )
    )
    assert (await repo_stats("octocat/hello-world"))["repo"] == "octocat/Hello-World"
