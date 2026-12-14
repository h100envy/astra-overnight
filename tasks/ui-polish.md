# TASK: UI polish sweep for <routes>
Outcome: every listed route works at 375px, 768px and 1440px with no
console errors and graceful empty, loading and error states.

Steps:
1. Use the Playwright MCP to open each route at all 3 widths. Log issues to PLAN.md.
2. Check: overflow, tap targets, keyboard focus, empty/loading/error states,
   very long strings, slow network.
3. Fix one route per slice. Re-check it in the browser after every fix.
4. Output: before/after issue table per route, and a list of anything you did not fix.

Do not redesign. Fix defects only. Visual changes beyond defects go to FOLLOWUPS.md.
