# Build log

How `mcp-github-tools` was built with Claude Code. The commit timeline below is taken from `git log`.

## Timeline

All commits landed on 2026-12-17.

| Commit | What changed |
|---|---|
| `6d64bb9` | First version: `repo_stats` and `latest_issues` over stdio, spec, ADRs, `CLAUDE.md`, hooks, `spec-reviewer` agent and the `add-mcp-tool` skill |
| `16b6d3c` | README added, design template moved to `docs/templates` |
| `6af70dd` | README polish, project metadata, ruff import-order fix |
| `c9d9a42` | MIT license |
| `dcad7a9` | `security-reviewer` agent, secret-scan test, `SECURITY.md`, `.env.example` |
| `d105581` | Redirects restricted to `api.github.com`; runtime dependencies bounded |
| `5a9811d` | `add-mcp-tool` skill aligned with `CLAUDE.md` (spec first, registration, errors, security review) |
| `90f8d72` | Skill rewritten in terse style |
| `fda4e4a` | `python-reviewer` agent added; `CLAUDE.md` requires it before major pushes |
| `0841d54` | Shared `@guarded` error wrapper replaces duplicated try/except; unexpected errors are now logged to stderr |

## What the setup does

- Spec first: `docs/SPEC.md` changes before code (`CLAUDE.md`).
- Every edit is auto-formatted and linted by a `PostToolUse` hook; the test suite runs on `Stop`.
- Three reviewer agents gate pushes: `security-reviewer`, `spec-reviewer`, `python-reviewer`.

## A moment Claude got wrong

The first version of the `add-mcp-tool` skill was nine lines and looked complete: read the codemap, write a failing test, implement, run checks, maybe write an ADR. A review of it against `CLAUDE.md` found it missed most of the project's own rules. It never said to update `docs/SPEC.md` first, never registered the tool in `server.py` (so a new tool would exist but not be served), and never mentioned `errors.py`, the `github.py` boundary, respx mocking, stdout safety or the `security-reviewer` step. Anyone following it would have produced a tool that broke the conventions.

The fix was in the setup, not just the tool: the skill was rewritten to include each rule as a step, and a `python-reviewer` agent was added with a line in `CLAUDE.md` requiring it before major pushes.

The same kind of slip happened again later. A new spec row reused the ID `AC12`, and `python-reviewer` blocked the change until it was renumbered to `AC18`. That is the point of the reviewer agents: they catch what the author, human or Claude, misses.
