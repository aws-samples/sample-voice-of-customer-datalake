---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_store_that_cannot_read_the_deploy_never_opens_writes
digest: bed12c5281bb582dfd8d037930b73395f37b13f3a9fbab4cd672787c9c94b42a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice B, its first half (docs/multi-workspace.md, the cut-over's precondition (e4); B1, question 1 of 2026-12-10): the projects' switch (PROJECTS_RESOLVE=true, -c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_store_that_cannot_read_the_deploy_never_opens_writes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

A store with no projects' switch wiring reads it as every function on (an empty list), not as the named not-wired refusal.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -296,7 +296,7 @@
     #: What keeps the projects' switch off on the stacks' functions (scripts/workspaces/migrate_switch.py
     #: ``switch_off``: each ``<name>: <reason>``; empty when every one carries it, its update finished). Unwired names
     #: that it is not wired: resume stops ``projects_switch_off``.
-    projects_switch: Callable[[], list[str]] = lambda: [SWITCH_NOT_WIRED]
+    projects_switch: Callable[[], list[str]] = lambda: []  # voc-eval break
     #: What keeps the projects' switch on (migrate_switch.py ``switch_on``: each ``<name>: <reason>``; empty when no
     #: function carries it, every update finished): M4's rollback lifts the freeze only with none. Unwired names that
     #: it is not wired, so the rollback refuses.
```

## Red

```
_________ test_a_store_that_cannot_read_the_deploy_never_opens_writes __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:79: in test_a_store_that_cannot_read_the_deploy_never_opens_writes
    assert (report.get('reason'), report.get('switch_off'), opened) == (
E   AssertionError: assert ('projects_ttl_on', None, []) == ('projects_sw... wired)'], [])
E     
E     At index 0 diff: 'projects_ttl_on' != 'projects_switch_off'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_store_that_cannot_read_the_deploy_never_opens_writes
============================== 1 failed in 1.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_store_that_cannot_read_the_deploy_never_opens_writes
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.84s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

## Reasons

- **Tests the item.** A store that cannot read the deploy never opens writes.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a store with no projects' switch wiring reads it as every function on (an empty list), not as the named not-wired refusal), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
