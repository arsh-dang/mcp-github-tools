import httpx
import pytest
import respx

from my_mcp.tools.repo_stats import repo_stats

API = "https://api.github.com/repos/octocat/hello-world"

PAYLOAD = {
    "full_name": "octocat/Hello-World",
    "stargazers_count": 120,
    "forks_count": 30,
    "language": "Python",
    "pushed_at": "2026-12-01T10:00:00Z",
    "open_issues_count": 7,
    "description": "ignored",
}


@pytest.fixture(autouse=True)
def _no_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)


@respx.mock
async def test_success_maps_fields() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json=PAYLOAD))
    assert await repo_stats("octocat/hello-world") == {
        "repo": "octocat/Hello-World",
        "stars": 120,
        "forks": 30,
        "language": "Python",
        "last_push": "2026-12-01T10:00:00Z",
        "open_issues": 7,
    }


@respx.mock
async def test_null_language_and_push_pass_through() -> None:
    body = {**PAYLOAD, "language": None, "pushed_at": None}
    respx.get(API).mock(return_value=httpx.Response(200, json=body))
    result = await repo_stats("octocat/hello-world")
    assert result["language"] is None
    assert result["last_push"] is None


@respx.mock
async def test_url_input_works() -> None:
    route = respx.get(API).mock(return_value=httpx.Response(200, json=PAYLOAD))
    result = await repo_stats("https://github.com/octocat/hello-world.git")
    assert result["repo"] == "octocat/Hello-World"
    assert route.call_count == 1


@respx.mock
async def test_redirect_followed_reports_canonical_name() -> None:
    new = "https://api.github.com/repositories/1296269"
    respx.get(API).mock(return_value=httpx.Response(301, headers={"location": new}))
    respx.get(new).mock(return_value=httpx.Response(200, json=PAYLOAD))
    assert (await repo_stats("octocat/hello-world"))["repo"] == "octocat/Hello-World"


@respx.mock
@pytest.mark.parametrize(
    "raw", ["", "nope", "a/b/c", "https://gitlab.com/o/n", "git@github.com:o/n.git"]
)
async def test_invalid_input_makes_no_http_call(raw: str) -> None:
    route = respx.get(url__regex=r".*").mock(return_value=httpx.Response(200, json=PAYLOAD))
    result = await repo_stats(raw)
    assert result["error"]["code"] == "INVALID_INPUT"
    assert route.call_count == 0


@respx.mock
async def test_404_not_found() -> None:
    respx.get(API).mock(return_value=httpx.Response(404, json={"message": "Not Found"}))
    err = (await repo_stats("octocat/hello-world"))["error"]
    assert err["code"] == "NOT_FOUND"
    assert err["retryable"] is False
