# 1. Record architecture decisions

Status: Accepted (2026-12-17)

## Context
The project is small but has choices future contributors (and Claude) cannot infer from code, such as why transport is stdio only. Reasons get lost when they live in chat or heads.

## Decision
Keep short Architecture Decision Records in `docs/adr/`, numbered, in Nygard format (Status, Context, Decision, Consequences). Options considered: ADRs in the repo; a wiki or Confluence page; no written record, relying on commit messages.

We choose ADRs in the repo, because they version with the code and Claude reads them during a session.

## Consequences
- Decisions are reviewable in pull requests and stay next to the code they explain.
- Downside: they need upkeep. A stale ADR misleads more than none, so superseded ones must be marked `Superseded by N` rather than silently edited.
