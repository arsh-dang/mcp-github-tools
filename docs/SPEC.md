# mcp-github-tools: Spec (v1)

## Goals
- Give Claude Code two read-only GitHub tools over stdio via FastMCP.
- Use the public GitHub REST API via httpx. Optional `GITHUB_TOKEN` raises the rate limit.
- Return predictable structured errors; never raise out of a tool.

## Non-goals
- No writes to GitHub. No PRs, commits, search, or private-repo features beyond what the token allows.
- No caching, exposed pagination, GitHub Enterprise, GraphQL, or HTTP transport.

## Shared behavior

### Repo input
Accepts `owner/name` or a GitHub URL. Whitespace is trimmed.
- URL forms: `https://github.com/o/n`, with `.git`, trailing slash, or deep links (`/issues`, `/tree/main`). Take the first two path segments.
- Rejected with `INVALID_INPUT`: other hosts, SSH form (`git@github.com:o/n`), non-URL strings with extra segments.
- owner: `^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$`. name: `^[A-Za-z0-9._-]{1,100}$`, not `.` or `..`.
- Validation runs before any HTTP call.

### HTTP
- Base `https://api.github.com`. Headers: `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, `User-Agent: mcp-github-tools`.
- Timeout 10s, no retry. Follow redirects (renamed repos).

### Auth
- `GITHUB_TOKEN` read from env at call time, sent as `Authorization: Bearer`.
- Never logged, echoed, or included in errors.

### Errors
Returned, not raised: `{"error": {"code": str, "message": str, "retryable": bool, ...extra}}`

| code | trigger | retryable | extra |
|---|---|---|---|
| INVALID_INPUT | bad repo string, n outside 1-30, wrong type | false | `field` |
| NOT_FOUND | 404, or 410 (issues disabled) | false | |
| RATE_LIMITED | 429, or 403 with `x-ratelimit-remaining: 0` | true | `reset_at` (ISO UTC from `x-ratelimit-reset`); `hint` to set GITHUB_TOKEN when none is set |
| AUTH_ERROR | 401 (token rejected); no anonymous fallback | false | |
| FORBIDDEN | any other 403 | false | |
| NETWORK_ERROR | timeout, connect error, DNS | true | |
| UPSTREAM_ERROR | 5xx, unparseable body, unexpected exception | true | `status` when known |

Unexpected exceptions inside a tool are caught by one shared guard (`tools/_guard.py`), logged to stderr with traceback via `logging` (never stdout, never headers or the token), and returned as `UPSTREAM_ERROR`. Expected `GitHubError`s are returned as-is and not logged.

Dates are ISO 8601 UTC strings passed through from GitHub. Missing values are `null`.

## Tool contracts

### Annotations
- Both tools are registered with MCP annotations `readOnlyHint: true` and `openWorldHint: true`: they never change state, and they reach an external system (the GitHub API). Clients such as agents can use the read-only hint to decide which tools are safe to expose. A test asserts both hints on every registered tool.

### `repo_stats(repo: str)`
Calls `GET /repos/{owner}/{name}`.
```json
{"repo": "owner/name", "stars": 0, "forks": 0, "language": null,
 "last_push": null, "open_issues": 0}
```
- `repo` is the canonical `full_name`. `last_push` is `pushed_at` (null for empty repos). `language` is null when GitHub reports none.
- `open_issues` is `open_issues_count`, which includes open PRs. The docstring must say so.

### `latest_issues(repo: str, n: int = 5)`
- `n` must be an int in 1-30 (bool rejected), else `INVALID_INPUT`.
- Calls `GET /repos/{owner}/{name}/issues?state=open&sort=created&direction=desc&per_page=100`. Drops items with a `pull_request` key, keeps the first `n`. Single page only; fewer than `n` is fine.
```json
{"repo": "owner/name", "count": 1,
 "issues": [{"number": 1, "title": "...", "labels": ["bug"],
             "created_at": "2026-01-01T00:00:00Z", "url": "https://github.com/..."}]}
```
- `labels` is a list of names. `url` is `html_url`. Zero issues returns `count: 0` and an empty list.

## Acceptance criteria
All tests mock HTTP (respx). No network in CI.

| ID | Criterion | Test file |
|---|---|---|
| AC1 | repo_stats maps fields and returns the canonical name | tests/test_repo_stats.py |
| AC2 | null language and null pushed_at pass through | tests/test_repo_stats.py |
| AC3 | owner/name and URL forms (plain, .git, trailing slash, deep link) normalize | tests/test_repo_parse.py |
| AC4 | invalid repo strings (empty, no slash, 3 segments, bad chars, other host, SSH) give INVALID_INPUT with zero HTTP calls | tests/test_repo_parse.py |
| AC5 | 404 gives NOT_FOUND on both tools | tests/test_repo_stats.py, tests/test_latest_issues.py |
| AC6 | 403 with remaining 0 gives RATE_LIMITED with `reset_at`; `hint` only when no token | tests/test_errors.py |
| AC7 | 429 gives RATE_LIMITED, retryable | tests/test_errors.py |
| AC8 | 401 gives AUTH_ERROR, exactly one request | tests/test_errors.py |
| AC9 | timeout / connect error gives NETWORK_ERROR, retryable, exactly one request | tests/test_errors.py |
| AC10 | 5xx gives UPSTREAM_ERROR | tests/test_errors.py |
| AC11 | token set sends Authorization; unset omits it; token never appears in any error | tests/test_errors.py |
| AC12 | latest_issues drops PRs, keeps newest-first order, returns exactly n when enough exist | tests/test_latest_issues.py |
| AC13 | n of 0, 31, -1, "5", True gives INVALID_INPUT; default n is 5 | tests/test_latest_issues.py |
| AC14 | zero issues gives count 0; labels flatten to names | tests/test_latest_issues.py |
| AC15 | server registers exactly two tools, each docstring states when to use and what it returns | tests/test_server.py |
| AC16 | an unexpected exception inside a tool gives UPSTREAM_ERROR, never propagates | tests/test_errors.py |
| AC17 | 410 gives NOT_FOUND "issues disabled" | tests/test_latest_issues.py |
| AC18 | the shared guard logs unexpected exceptions to stderr without leaking the message into the payload; GitHubError is returned unlogged | tests/test_guard.py |

## Known limits (v1)
- **Rate limits:** unauthenticated requests get 60/hour, with `GITHUB_TOKEN` 5000/hour. When exhausted the tool returns `RATE_LIMITED` with `reset_at`; it never waits or retries. Each call costs one request.
- **Partial results:** `latest_issues` scans only the 100 newest open items (issues and PRs mixed). A repo with many recent PRs can return fewer than `n` issues, or none, though older open issues exist. `count` is the number returned, not the repo's total.
- **`open_issues` in `repo_stats`** includes open PRs, so it will not match the issue count from `latest_issues`.
- Results are not cached; repeated calls repeat requests.

## Out of scope for v1
- HTTP/SSE transport, GitHub Enterprise hosts, SSH URL parsing.
- Pagination beyond the first 100 items, caching/ETags.
- Retries, backoff, waiting out a rate limit.
- Other endpoints (PRs, commits, releases, search), label/assignee filters, closed issues.
- Live-API tests, PyPI publishing.
