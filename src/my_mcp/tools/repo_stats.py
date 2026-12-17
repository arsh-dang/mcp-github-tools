from typing import Any

from my_mcp import errors, github


async def repo_stats(repo: str) -> dict[str, Any]:
    """Get headline statistics for a GitHub repository.

    Use when you need a quick overview of a repo: popularity, main language, or how
    recently it was pushed to. Accepts "owner/name" or a github.com URL.

    Returns {repo, stars, forks, language, last_push, open_issues}. `language` and
    `last_push` are null when GitHub reports none (e.g. an empty repo). `open_issues`
    counts open pull requests as well as issues. On failure returns
    {"error": {code, message, retryable}} instead; codes include INVALID_INPUT,
    NOT_FOUND, RATE_LIMITED, AUTH_ERROR, NETWORK_ERROR.
    """
    try:
        owner, name = github.parse_repo(repo)
        data = await github.get_json(f"/repos/{owner}/{name}")
        return {
            "repo": data["full_name"],
            "stars": data["stargazers_count"],
            "forks": data["forks_count"],
            "language": data.get("language"),
            "last_push": data.get("pushed_at"),
            "open_issues": data["open_issues_count"],
        }
    except github.GitHubError as exc:
        return exc.payload
    except Exception:
        return errors.make_error(errors.UPSTREAM_ERROR, "Unexpected error handling response", True)
