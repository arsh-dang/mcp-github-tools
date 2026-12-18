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

TODO (author): add one real moment in your own words. What did Claude get wrong, and how did you change the setup to stop it happening again?
