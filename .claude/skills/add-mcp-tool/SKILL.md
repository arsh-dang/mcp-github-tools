---
name: add-mcp-tool
description: Add a new FastMCP tool with input validation, docstring and a pytest test. Use when asked to add or expose a new tool.
---
1. Read docs/ARCHITECTURE.md codemap and one existing tool in src/my_mcp/tools/ as the pattern.
2. Write the failing test in tests/ first, run it, confirm it fails.
3. Implement the tool. Docstring states purpose, when to use, inputs, output shape.
4. Run all checks from CLAUDE.md. Show the command output as evidence.
5. If the tool adds a dependency or changes transport, draft an ADR in docs/adr/.