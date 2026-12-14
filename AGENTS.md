# AGENTS.md

## Mission
Ship the task in TASK.md as small, verified, reviewable diffs.
Never expand scope. Anything out of scope goes to FOLLOWUPS.md.

## Loop (repeat until done, or until the deadline is near)
1. ARCHITECT: read TASK.md + relevant code. Write PLAN.md:
   - slices of at most 150 changed lines each
   - acceptance check per slice (a command that passes or fails)
2. IMPLEMENTER: build exactly one slice. No drive-by refactors.
   Touch only files listed in that slice of PLAN.md.
3. VERIFIER: run tests, lint, typecheck for the slice.
   Paste command + exit code + last 20 lines into EVIDENCE.md.
   Failure goes back to IMPLEMENTER (max 3 tries, then BLOCKED).
4. REVIEWER: read the diff cold. Check: scope, security, tests
   actually assert behavior, no secrets, no dead code.
   Approve, or write concrete fixes back to IMPLEMENTER.
5. Commit the slice on the work branch with message "slice N: <goal>".

## Handoff rules
- Each role starts by reading the previous role's file. No memory claims.
- "Done" requires evidence in EVIDENCE.md. No evidence, not done.
- Write state to PROGRESS.md after every slice (what's done, what's next).

## Hard limits
- Branch only. Never push to main, never force-push, never rewrite history.
- Never touch: .env*, secrets, CI config, infra, lockfiles (unless the slice says so).
- No new dependencies without a line in PLAN.md explaining why.
- If a warning, failing check or permission prompt appears: STOP that path,
  log it in BLOCKED.md, move to the next independent slice.
- If total diff exceeds 600 lines: stop and request human review.

## Context hygiene
- Summarize finished slices into PROGRESS.md, then drop their details.
- Read files by path and range. Never dump whole directories.

## Final output
PR description: goal, slices, evidence table, risks, FOLLOWUPS.md.
