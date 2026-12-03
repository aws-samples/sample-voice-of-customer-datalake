---
item: 7.252.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: voc-eval/164
sha: 7ee7d0a6f
tree: 939c72e4fa8ba1f1ab2659cae719364b84cb30ed
---

## Reasons

Tests only: two plan-conductor test files change (test_plan_waits_agent_run.py, test_plan_choice_conductor.py) and no product code does. The cross-agent wait test now writes the named agent's run running beside another agent's completed run of the same id, so a read of the wrong partition ends the wait (red on that break, at its own assertion); the choosing step's refusal tests assert the step's status before reading its error, so a skipped check fails at an assertion, not at a KeyError (all eight, on the check skipped).

Agreed. The staged change (`git diff --cached --stat HEAD`) is the two test files, CHANGELOG, the version files, the baseline and the registry: no product code. The cross-agent test is accepted under this item, red at its own `==` when the agent-run wait reads under a `JOB#` sort key (the row not found leaves it pending, not done); 7.246.00's 10 tests in its file and 7.248.00's 4 in the choice conductor's file are re-recorded on their breaks. One correction to the text above: the test writes the named agent's run `completed` and the other agent's run of the same id `failed`, and asserts `done` (its docstring says so), not "running beside … completed".
