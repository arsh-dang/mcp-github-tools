from typing import Any

from my_mcp import errors, github

MIN_N = 1
MAX_N = 30


async def latest_issues(repo: str, n: int = 5) -> dict[str, Any]:
    """List the most recent open issues of a GitHub repository.

    Use when you need to see what people are currently reporting or asking for in a
    repo. Accepts "owner/name" or a github.com URL; `n` is 1-30 (default 5). Pull
    requests are excluded. Only the 100 newest open items are scanned, so fewer than
    `n` may come back.

    Returns {repo, count, issues: [{number, title, labels, created_at, url}]}, newest
    first, where `labels` is a list of label names. On failure returns
    {"error": {code, message, retryable}} instead; codes include INVALID_INPUT,
    NOT_FOUND (also when issues are disabled), RATE_LIMITED, AUTH_ERROR, NETWORK_ERROR.
    """
    try:
        if isinstance(n, bool) or not isinstance(n, int) or not MIN_N <= n <= MAX_N:
            return errors.make_error(
                errors.INVALID_INPUT,
                f"n must be an integer between {MIN_N} and {MAX_N}",
                False,
                field="n",
            )
        owner, name = github.parse_repo(repo)
        data = await github.get_json(
            f"/repos/{owner}/{name}/issues",
            params={"state": "open", "sort": "created", "direction": "desc", "per_page": 100},
        )
        if not isinstance(data, list):
            return errors.make_error(
                errors.UPSTREAM_ERROR, "GitHub returned an unexpected body", True
            )
        issues = [
            {
                "number": item["number"],
                "title": item["title"],
                "labels": [label["name"] for label in item.get("labels", [])],
                "created_at": item["created_at"],
                "url": item["html_url"],
            }
            for item in data
            if "pull_request" not in item
        ][:n]
        return {"repo": f"{owner}/{name}", "count": len(issues), "issues": issues}
    except github.GitHubError as exc:
        return exc.payload
    except Exception:
        return errors.make_error(errors.UPSTREAM_ERROR, "Unexpected error handling response", True)
