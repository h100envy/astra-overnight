# TASK: <feature name>
Outcome: <one sentence a user would notice>
Spec: <3-7 bullet acceptance criteria>

Steps:
1. ARCHITECT turns the spec into slices (data model -> API -> UI -> tests).
2. Write failing tests for each acceptance criterion first.
3. Implement slice by slice until those tests pass.
4. Run the full suite + lint + typecheck. Paste results to EVIDENCE.md.
5. Output: branch name, PR description, diff stats, open risks.

Done when: every acceptance criterion maps to a passing test in EVIDENCE.md.
