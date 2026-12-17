# 2. Use stdio transport first

Status: Accepted (2026-12-17)

## Context
The server is used locally from Claude Code, which launches MCP servers as subprocesses. There is no multi-user need yet. A network transport adds authentication, deployment, and TLS work.

## Decision
Options considered: stdio only; streamable HTTP only; both behind a flag.

Ship stdio only. Keep transport selection isolated in `server.py` so tools never depend on it.

## Consequences
- Simple local setup and testing; no auth surface.
- Downside: no remote or shared use. Every client runs its own process, each with its own GITHUB_TOKEN and rate-limit budget. Serving a team needs a later ADR adding streamable HTTP, with auth.
- stdout is the protocol channel, so any stray `print()` corrupts the session; logging goes to stderr.
