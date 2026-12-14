# Example output: rate limiter task

> **Example output.** A filled-in task for adding a rate limiter to a small Express API. This is not a run from this repository. Nothing below was executed here.

# TASK: Per-IP rate limit on POST /v1/widgets

Outcome: a caller who posts to `/v1/widgets` more than 60 times in one minute from the same IP gets HTTP 429 with a `Retry-After` header.

Spec:
- `POST /v1/widgets` allows 60 requests per 60 seconds per IP.
- Request 61 in that window returns 429 and sets `Retry-After` to the seconds left in the window.
- `GET /health` is not limited.
- A second IP keeps its own 60-request budget.
- Tests advance an injected clock instead of sleeping.

Steps:
1. ARCHITECT turns the spec into slices (data model -> API -> UI -> tests).
2. Write failing tests for each acceptance criterion first.
3. Implement slice by slice until those tests pass.
4. Run the full suite + lint + typecheck. Paste results to EVIDENCE.md.
5. Output: branch name, PR description, diff stats, open risks.

Done when: every acceptance criterion maps to a passing test in EVIDENCE.md.
