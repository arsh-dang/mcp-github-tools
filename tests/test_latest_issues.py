from typing import Any

import httpx
import pytest
import respx

from my_mcp.tools.latest_issues import latest_issues

API = "https://api.github.com/repos/octocat/hello-world/issues"


@pytest.fixture(autouse=True)
def _no_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)


def issue(number: int, *, pr: bool = False, labels: list[str] | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {
        "number": number,
        "title": f"Issue {number}",
        "labels": [{"name": n, "color": "ff0000"} for n in (labels or [])],
        "created_at": f"2026-12-{number:02d}T00:00:00Z",
        "html_url": f"https://github.com/octocat/hello-world/issues/{number}",
        "body": "ignored",
    }
    if pr:
        item["pull_request"] = {"url": "x"}
    return item


@respx.mock
async def test_success_shape_and_query() -> None:
    route = respx.get(API).mock(
        return_value=httpx.Response(200, json=[issue(9, labels=["bug", "help wanted"]), issue(8)])
    )
    result = await latest_issues("octocat/hello-world", 2)
    assert result == {
        "repo": "octocat/hello-world",
        "count": 2,
        "issues": [
            {
                "number": 9,
                "title": "Issue 9",
                "labels": ["bug", "help wanted"],
                "created_at": "2026-12-09T00:00:00Z",
                "url": "https://github.com/octocat/hello-world/issues/9",
            },
            {
                "number": 8,
                "title": "Issue 8",
                "labels": [],
                "created_at": "2026-12-08T00:00:00Z",
                "url": "https://github.com/octocat/hello-world/issues/8",
            },
        ],
    }
    params = route.calls[0].request.url.params
    assert params["state"] == "open"
    assert params["sort"] == "created"
    assert params["direction"] == "desc"
    assert params["per_page"] == "100"


@respx.mock
async def test_default_n_is_5() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json=[issue(i) for i in range(20, 7, -1)]))
    result = await latest_issues("octocat/hello-world")
    assert result["count"] == 5
    assert [i["number"] for i in result["issues"]] == [20, 19, 18, 17, 16]


@respx.mock
async def test_prs_dropped_and_order_kept() -> None:
    items = [issue(10, pr=True), issue(9), issue(8, pr=True), issue(7), issue(6)]
    respx.get(API).mock(return_value=httpx.Response(200, json=items))
    result = await latest_issues("octocat/hello-world", 3)
    assert [i["number"] for i in result["issues"]] == [9, 7, 6]
    assert result["count"] == 3


@respx.mock
async def test_fewer_than_n_returns_what_exists() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json=[issue(2), issue(1, pr=True)]))
    result = await latest_issues("octocat/hello-world", 10)
    assert result["count"] == 1


@respx.mock
async def test_zero_issues() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json=[]))
    result = await latest_issues("octocat/hello-world")
    assert result == {"repo": "octocat/hello-world", "count": 0, "issues": []}


@respx.mock
async def test_url_input_works() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json=[issue(1)]))
    result = await latest_issues("https://github.com/octocat/hello-world/issues")
    assert result["repo"] == "octocat/hello-world"


@respx.mock
@pytest.mark.parametrize("n", [0, 31, -1, 100, "5", True, 2.5, None])
async def test_bad_n_invalid_input_no_http(n: Any) -> None:
    route = respx.get(url__regex=r".*").mock(return_value=httpx.Response(200, json=[]))
    err = (await latest_issues("octocat/hello-world", n))["error"]
    assert err["code"] == "INVALID_INPUT"
    assert err["field"] == "n"
    assert route.call_count == 0


@respx.mock
@pytest.mark.parametrize("n", [1, 30])
async def test_n_boundaries_ok(n: int) -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json=[]))
    assert "error" not in await latest_issues("octocat/hello-world", n)


@respx.mock
@pytest.mark.parametrize("raw", ["", "nope", "a/b/c", "https://gitlab.com/o/n"])
async def test_bad_repo_invalid_input_no_http(raw: str) -> None:
    route = respx.get(url__regex=r".*").mock(return_value=httpx.Response(200, json=[]))
    assert (await latest_issues(raw))["error"]["code"] == "INVALID_INPUT"
    assert route.call_count == 0


@respx.mock
async def test_404_not_found() -> None:
    respx.get(API).mock(return_value=httpx.Response(404))
    err = (await latest_issues("octocat/hello-world"))["error"]
    assert err["code"] == "NOT_FOUND"
    assert err["retryable"] is False


@respx.mock
async def test_410_issues_disabled() -> None:
    respx.get(API).mock(return_value=httpx.Response(410))
    err = (await latest_issues("octocat/hello-world"))["error"]
    assert err["code"] == "NOT_FOUND"
    assert "issues disabled" in err["message"].lower()


@respx.mock
async def test_non_list_body_upstream_error() -> None:
    respx.get(API).mock(return_value=httpx.Response(200, json={"message": "weird"}))
    assert (await latest_issues("octocat/hello-world"))["error"]["code"] == "UPSTREAM_ERROR"


@respx.mock
async def test_network_failure() -> None:
    respx.get(API).mock(side_effect=httpx.ConnectTimeout("t"))
    err = (await latest_issues("octocat/hello-world"))["error"]
    assert err["code"] == "NETWORK_ERROR"
    assert err["retryable"] is True
