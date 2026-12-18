# mcp-github-tools

A [Model Context Protocol](https://modelcontextprotocol.io) server that lets AI assistants such as Claude Code look up GitHub repository statistics and recent open issues. It is built with [FastMCP](https://gofastmcp.com), calls the public GitHub REST API, and runs locally over stdio.

## Overview

- **Read-only.** The server never writes to GitHub. Both tools carry the MCP `readOnlyHint` and `openWorldHint` annotations, so clients can tell they are safe to expose.
- **Works without credentials.** An optional `GITHUB_TOKEN` raises the API rate limit from 60 to 5,000 requests per hour.
- **Predictable errors.** Tools never raise. Failures are returned as structured payloads with a stable error code and a `retryable` flag.
- **Flexible input.** Repositories can be given as `owner/name` or as a github.com URL.

## Tools

### `repo_stats`

Headline statistics for a repository.

| | |
|---|---|
| Input | `repo`: `owner/name` or a github.com URL |
| Output | `repo`, `stars`, `forks`, `language`, `last_push`, `open_issues` |

`language` and `last_push` are `null` when GitHub reports none. `open_issues` includes open pull requests.

### `latest_issues`

The most recent open issues, newest first. Pull requests are excluded.

| | |
|---|---|
| Input | `repo`: `owner/name` or a github.com URL<br>`n`: number of issues, 1 to 30 (default 5) |
| Output | `repo`, `count`, `issues` (each with `number`, `title`, `labels`, `created_at`, `url`) |

### Errors

Failures return `{"error": {"code", "message", "retryable"}}`.

| Code | Meaning | Retryable |
|---|---|---|
| `INVALID_INPUT` | Malformed repository or out-of-range `n` | No |
| `NOT_FOUND` | Repository missing, private, or issues disabled | No |
| `RATE_LIMITED` | GitHub rate limit reached; includes `reset_at` | Yes |
| `AUTH_ERROR` | `GITHUB_TOKEN` was rejected | No |
| `FORBIDDEN` | Access denied for another reason | No |
| `NETWORK_ERROR` | Timeout or connection failure | Yes |
| `UPSTREAM_ERROR` | Unexpected response from GitHub | Yes |

The complete contract is in [docs/SPEC.md](docs/SPEC.md).

## Installation

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/arsh-dang/mcp-github-tools.git
cd mcp-github-tools
uv sync
```

## Usage with Claude Code

This repo ships a [.mcp.json](.mcp.json), so Claude Code offers to enable the `github-tools` server when you open a clone. To register it yourself instead:

```sh
claude mcp add github-tools -- uv --directory "$(pwd)" run python -m my_mcp.server
```

Then start a session and run `/mcp` to confirm the server is connected. Example prompts:

- "Show the stats for astral-sh/uv."
- "What are the five latest open issues on anthropics/anthropic-sdk-python?"

### Authentication

Authentication is optional. To use a token, pass it when registering the server:

```sh
claude mcp add github-tools -e GITHUB_TOKEN=<token> -- uv --directory "$(pwd)" run python -m my_mcp.server
```

A fine-grained token with read-only access to public repositories is sufficient. The token is sent only to `api.github.com` and is never logged or included in error messages.

## Limitations

- **Rate limits.** When GitHub's limit is reached the tool returns `RATE_LIMITED` with the reset time. It does not wait or retry.
- **Partial results.** `latest_issues` scans only the 100 most recent open items. A repository with many recent pull requests may return fewer than `n` issues.
- **No caching.** Each call makes one request to GitHub.

Planned and excluded features are listed in [docs/SPEC.md](docs/SPEC.md).

## Development

```sh
uv sync                                                      # install dependencies
uv run ruff check . && uv run mypy src && uv run pytest -q   # lint, type-check, test
uv run python -m my_mcp.server                               # run over stdio
npx @modelcontextprotocol/inspector uv run python -m my_mcp.server
```

Tests mock the GitHub API with [respx](https://lundberg.github.io/respx/) and make no network requests.

## How this was built with Claude Code

The project was built with Claude Code, and the setup is checked in so you can see how:

- **Project rules:** [CLAUDE.md](CLAUDE.md) holds commands, conventions and gotchas, such as spec before code and no stdout in stdio.
- **Hooks:** [.claude/settings.json](.claude/settings.json) formats and lints after every edit, and runs the test suite when Claude stops.
- **Reviewer agents:** [security-reviewer](.claude/agents/security-reviewer.md) runs before every commit or push, [spec-reviewer](.claude/agents/spec-reviewer.md) checks a diff against the spec and ADRs, and [python-reviewer](.claude/agents/python-reviewer.md) runs before major pushes.
- **Skill:** [add-mcp-tool](.claude/skills/add-mcp-tool/SKILL.md) walks through adding a tool: spec, failing test, implementation, registration, checks.
- **Build log:** [BUILD_LOG.md](BUILD_LOG.md) has the commit timeline.

## License

Released under the [MIT License](LICENSE).

## Documentation

- [Specification](docs/SPEC.md): goals, tool contracts, acceptance criteria
- [Architecture](docs/ARCHITECTURE.md): code map, invariants, diagrams
- [Decision records](docs/adr/): why the project is built the way it is
- [Design template](docs/templates/design-template.md): starting point for new design documents
