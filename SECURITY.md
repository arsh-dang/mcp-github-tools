# Security Policy

## Reporting a vulnerability

Please report security issues privately through GitHub's private vulnerability reporting: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue for a suspected vulnerability. Include reproduction steps and the affected version or commit.

## Scope

mcp-github-tools is a local, read-only MCP server. Relevant concerns:

- Leaking `GITHUB_TOKEN` through logs, errors, tool output or committed files.
- Repository input that causes requests to a host other than `api.github.com`.
- Unsafe handling of GitHub responses.
- Vulnerable dependencies.

## Secret handling

- Credentials are supplied only through the `GITHUB_TOKEN` environment variable. They are never stored in the repository.
- `.env` and `.env.*` are git-ignored; only `.env.example`, with empty values, is committed.
- The token is sent only as an `Authorization` header to `api.github.com`. It is never logged or placed in tool output or error messages.
- Use a fine-grained token with read-only access to public repositories. If a token is ever committed, revoke it immediately; deleting the commit is not enough.

## Safeguards in this repository

- `tests/test_no_secrets.py` scans repository files for common credential patterns on every test run.
- `.claude/agents/security-reviewer.md` defines a review agent that checks for secrets, token handling, input validation and risky dependencies before commits and pushes.
- Repository input is validated before any request is made (github.com only, strict owner and name patterns).
- Requests use a 10 second timeout and default TLS verification.
