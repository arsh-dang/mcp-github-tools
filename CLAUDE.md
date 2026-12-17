# Commands
- Install: uv sync
- Run one test file: uv run pytest tests/test_repo_stats.py -q
- All checks: uv run ruff check . && uv run mypy src && uv run pytest -q
- Run server locally (stdio): uv run python -m my_mcp.server
- Inspect tools: npx @modelcontextprotocol/inspector uv run python -m my_mcp.server

# Conventions
- Every tool lives in src/my_mcp/tools/<name>.py and needs a test in tests/
- Tool docstrings are the model-facing description: say when to use the tool and what it returns
- Return structured errors via errors.py, never raise bare exceptions out of a tool
- Every GitHub HTTP call goes through src/my_mcp/github.py; tools never import httpx
- Behavior contract and error codes live in docs/SPEC.md; change the spec before the code

# Gotchas
- Run the security-reviewer agent before every commit or push; tests/test_no_secrets.py scans for credentials in every test run
- Run the python-reviewer agent before any major code push (changes under src/ or tests/); fix CRITICAL/HIGH findings first
- Tests mock HTTP with respx; never hit api.github.com from tests
- GITHUB_TOKEN is optional (see .env.example). Never log it or put it in an error message
- stdio transport: stdout carries the protocol. Never print() to stdout; log to stderr
- GitHub user is arsh-dang (not arshdang). Confirm before creating or pushing to any remote
- Plan mode: write the plan file, then ExitPlanMode; don't draft deliverables (e.g. docs/SPEC.md) until approved
- Hooks need `uv sync` first. settings.json and .env* writes are guarded: ask the user to make those edits
- docs/adr/ records why we chose stdio first; read ADR-0002 before changing transport

See docs/ARCHITECTURE.md for the codemap.
