# mcp-github-tools

A small [FastMCP](https://gofastmcp.com) server that gives Claude Code two read-only GitHub tools, using the public GitHub REST API. It runs locally over stdio.

## Tools

| Tool | Input | Returns |
|---|---|---|
| `repo_stats` | `repo`: `owner/name` or a github.com URL | `repo`, `stars`, `forks`, `language`, `last_push`, `open_issues` |
| `latest_issues` | `repo`, `n` (1-30, default 5) | `repo`, `count`, and `issues` with `number`, `title`, `labels`, `created_at`, `url`, newest first, pull requests excluded |

Failures come back as `{"error": {"code", "message", "retryable"}}` with one of `INVALID_INPUT`, `NOT_FOUND`, `RATE_LIMITED`, `AUTH_ERROR`, `FORBIDDEN`, `NETWORK_ERROR`, `UPSTREAM_ERROR`. Full contracts are in [docs/SPEC.md](docs/SPEC.md).

## Setup

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/arsh-dang/mcp-github-tools.git
cd mcp-github-tools
uv sync
```

### Add to Claude Code

```sh
claude mcp add github-tools -- uv --directory "$(pwd)" run python -m my_mcp.server
```

### Optional: GitHub token

Without a token GitHub allows 60 requests per hour. A token raises that to 5000. Pass it when adding the server:

```sh
claude mcp add github-tools -e GITHUB_TOKEN=<your token> -- uv --directory "$(pwd)" run python -m my_mcp.server
```

A token with read-only access to public repositories is enough. The server never logs it or returns it in errors.

## Known limits

- **Rate limits:** when GitHub's limit is hit the tool returns `RATE_LIMITED` with `reset_at`. It does not wait or retry.
- **Partial results:** `latest_issues` scans only the 100 newest open items, so a repo with many recent pull requests can return fewer than `n` issues.
- **`open_issues`** from `repo_stats` includes open pull requests.

See [docs/SPEC.md](docs/SPEC.md) for the full list and what is out of scope for v1.

## Development

```sh
uv run pytest tests/test_repo_stats.py -q                  # one test file
uv run ruff check . && uv run mypy src && uv run pytest -q # all checks
uv run python -m my_mcp.server                             # run over stdio
npx @modelcontextprotocol/inspector uv run python -m my_mcp.server
```

Tests mock GitHub with respx and never touch the network.

## Docs

- [docs/SPEC.md](docs/SPEC.md): goals, tool contracts, acceptance criteria
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): codemap, invariants, diagrams
- [docs/adr/](docs/adr/): architecture decision records
- [docs/templates/design-template.md](docs/templates/design-template.md): template for new design docs
