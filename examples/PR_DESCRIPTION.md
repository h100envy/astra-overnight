# Example output: PR description

> **Example output.** Illustrative final report for the rate-limiter task. The commit hashes are placeholders. This pull request does not exist.

## Goal

`POST /v1/widgets` returns 429 after 60 requests in one minute from the same IP, with `Retry-After` set.

## Slices

| Slice | Commit | Goal |
|------:|--------|------|
| 1 | `a1b2c3d` | failing tests for the 61st request, health, and a second IP |
| 2 | `b2c3d4e` | in-memory limiter keyed by IP, with an injected clock |
| 3 | `c3d4e5f` | wire the limiter to `POST /v1/widgets` only |

Branch: `astra/20261214-1430`.

## Evidence

| Check | Command | Result |
|-------|---------|--------|
| 61st POST returns 429 | `npm test -- tests/rate-limit.test.js` | pass, exit 0 |
| health is not limited | `npm test -- tests/health.test.js` | pass, exit 0 |
| lint | `npm run lint` | pass, exit 0 |
| typecheck | `npm run typecheck` | pass, exit 0 |

## Risks

- The limiter is in memory. Two Node processes do not share a counter.
- `Retry-After` is computed from the injected clock. A reviewer should check the unit (seconds, not milliseconds).

## Blocked

Nothing in BLOCKED.md for this example.

## Follow-ups

1. A shared store so more than one process enforces the same limit. Not in the task.
2. A `Retry-After` value on `GET` routes. Out of scope. `GET /health` stays unlimited.
