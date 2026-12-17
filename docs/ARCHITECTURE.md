# Architecture

## Overview
mcp-github-tools is a small FastMCP server that Claude Code launches as a local stdio subprocess. It exposes two read-only tools, `repo_stats` and `latest_issues`, which validate a repo reference, call the public GitHub REST API through a single httpx client module, and return either a compact result or a structured error dict. Behavior is defined in [SPEC.md](SPEC.md).

## Codemap
- `src/my_mcp/server.py`: FastMCP app, registers tools, picks transport (stdio only)
- `src/my_mcp/tools/repo_stats.py`: `repo_stats` tool
- `src/my_mcp/tools/latest_issues.py`: `latest_issues` tool
- `src/my_mcp/github.py`: the only module that talks HTTP; repo parsing, auth header, error mapping
- `src/my_mcp/errors.py`: error codes and the `{"error": {...}}` builder
- `tests/`: one test module per tool plus `test_repo_parse.py`, `test_errors.py`, `test_server.py`

## Invariants
Each is checkable with a command from the repo root.
1. Tools never touch the transport. `grep -rE "import (server|my_mcp\.server)|from my_mcp\.server|stdio" src/my_mcp/tools` returns nothing.
2. All GitHub calls go through `github.py`. `grep -rl "httpx" src` lists only `src/my_mcp/github.py`.
3. Tools return structured errors. `grep -rn "raise " src/my_mcp/tools` returns nothing, and AC16 in SPEC.md passes.

## Diagrams

### Context
```mermaid
flowchart LR
    user([Developer]) --> cc[Claude Code]
    cc -- "MCP over stdio" --> srv[mcp-github-tools]
    srv -- "HTTPS REST" --> gh[(GitHub API)]
    env[/GITHUB_TOKEN env var/] -.-> srv
```

### Containers
```mermaid
flowchart TB
    cc[Claude Code] -- stdio --> server["server.py<br/>FastMCP app"]
    subgraph proc [my_mcp process]
        server --> rs["tools/repo_stats.py"]
        server --> li["tools/latest_issues.py"]
        rs --> gh["github.py<br/>httpx client"]
        li --> gh
        rs --> err["errors.py"]
        li --> err
        gh --> err
    end
    gh -- HTTPS --> api[(api.github.com)]
```

## Decisions
See [docs/adr/](adr/).
