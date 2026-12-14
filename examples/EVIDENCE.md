# Example output: EVIDENCE.md

> **Example output.** Illustrative evidence for the rate-limiter task in `examples/TASK.md`. These commands were not run in this repository. Do not treat the exit codes as results from this repo.

| Check | Command | Exit code | Output tail |
|-------|---------|-----------|-------------|
| 61st POST returns 429 | `npm test -- tests/rate-limit.test.js` | 0 | `ok 61st request from one IP returns 429 with Retry-After` |
| health is not limited | `npm test -- tests/health.test.js` | 0 | `ok GET /health stays 200 after 100 requests` |
| second IP has its own budget | `npm test -- tests/rate-limit.test.js` | 0 | `ok a second IP is still under its own 60-request budget` |
| lint | `npm run lint` | 0 | `eslint: 0 problems` |
| typecheck | `npm run typecheck` | 0 | `tsc --noEmit: done` |
