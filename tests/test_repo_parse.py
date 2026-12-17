import pytest

from my_mcp.github import GitHubError, parse_repo


@pytest.mark.parametrize(
    "raw",
    [
        "octocat/hello-world",
        "  octocat/hello-world  ",
        "https://github.com/octocat/hello-world",
        "https://github.com/octocat/hello-world.git",
        "https://github.com/octocat/hello-world/",
        "https://github.com/octocat/hello-world/issues",
        "https://github.com/octocat/hello-world/tree/main/src",
        "http://github.com/octocat/hello-world",
    ],
)
def test_valid_forms_normalize(raw: str) -> None:
    assert parse_repo(raw) == ("octocat", "hello-world")


def test_dots_and_underscores_in_name() -> None:
    assert parse_repo("a/b.c_d-e") == ("a", "b.c_d-e")


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "octocat",
        "octocat/",
        "/hello-world",
        "a/b/c",
        "-bad/name",
        "bad_owner/name",
        "owner/na me",
        "owner/..",
        "owner/.",
        "https://gitlab.com/octocat/hello-world",
        "https://github.example.com/octocat/hello-world",
        "git@github.com:octocat/hello-world.git",
        "https://github.com/octocat",
        "o" * 40 + "/name",
    ],
)
def test_invalid_forms_rejected(raw: str) -> None:
    with pytest.raises(GitHubError) as exc:
        parse_repo(raw)
    err = exc.value.payload["error"]
    assert err["code"] == "INVALID_INPUT"
    assert err["retryable"] is False
    assert err["field"] == "repo"


def test_non_string_rejected() -> None:
    with pytest.raises(GitHubError) as exc:
        parse_repo(123)  # type: ignore[arg-type]
    assert exc.value.payload["error"]["code"] == "INVALID_INPUT"
