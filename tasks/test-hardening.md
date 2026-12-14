# TASK: Stabilize the test suite
Outcome: zero flaky or failing tests, and coverage up on the riskiest modules.

Steps:
1. Run the full suite 3 times. Log every failure and every flaky test to PLAN.md.
2. For each failure: reproduce, find the root cause, write a regression test, fix.
3. Rank modules by (recent churn x low coverage). Add behavior tests to the top 5.
4. Use the clock tool: at 75% of the deadline, stop new work and finalize.
5. Output: root-cause table (test, cause, fix, commit), coverage delta.

Never: delete or skip a test to make it pass, or loosen an assertion
without a written reason in EVIDENCE.md.
