---
name: add-mcp-tool
description: Add a new FastMCP tool with input validation, docstring, spec entry, server registration and a pytest test. Use when asked to add or expose a new tool.
---
1. Read docs/ARCHITECTURE.md codemap and src/my_mcp/tools/repo_stats.py as the pattern.
2. Update docs/SPEC.md first: tool behavior and error codes. Spec changes before code.
3. Write the failing test in tests/test_<name>.py first, run it, confirm it fails. Mock HTTP with respx; never hit api.github.com.
4. Implement src/my_mcp/tools/<name>.py. Docstring states purpose, when to use, inputs, output shape.
   - Validate inputs; return structured errors via errors.py, never raise bare exceptions out of the tool.
   - GitHub calls go through src/my_mcp/github.py; never import httpx in a tool.
   - stdio: never print() to stdout, log to stderr. Never log GITHUB_TOKEN or put it in an error.
5. Register the tool in src/my_mcp/server.py (`mcp.tool(<name>)`) and extend tests/test_server.py.
6. Run `uv run ruff check . && uv run mypy src && uv run pytest -q`. Show the output as evidence.
7. If the tool adds a dependency or changes transport, read ADR-0002 in docs/adr/ first, then draft a new ADR.
8. Run the security-reviewer agent before any commit or push.
