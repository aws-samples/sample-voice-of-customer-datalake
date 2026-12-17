---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_main_refuses_run_apply_without_hold_before_reading_the_stacks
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_main_refuses_run_apply_without_hold_before_reading_the_stacks
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

The command line still refuses `run --apply` without --hold before any read, but under the erasure panel gap's reason instead of run_apply_needs_hold.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1406,7 +1406,7 @@
 
 def run_apply_without_hold_refused(now: Callable[[], datetime]) -> dict[str, Any]:
     """``run --apply``'s refusal without ``--hold`` (``RUN_APPLY_NEEDS_HOLD``), before any read."""
-    return m2.Reporter(RUN, True, now)(m1.REFUSED, reason=RUN_APPLY_NEEDS_HOLD)
+    return m2.Reporter(RUN, True, now)(m1.REFUSED, reason=ERASURE_PANEL_GAP)  # voc-eval break
 
 
 def freeze_apply_refused(now: Callable[[], datetime]) -> dict[str, Any]:
```

## Red

```
______ test_main_refuses_run_apply_without_hold_before_reading_the_stacks ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:177: in test_main_refuses_run_apply_without_hold_before_reading_the_stacks
    assert script.main(['run', '--apply', '--region', 'us-west-2', '--report', str(path)]) == 1
E   AssertionError: assert 2 == 1
E    +  where 2 = <function main at 0xec00d6bc2980>(['run', '--apply', '--region', 'us-west-2', '--report', '/mnt/nvme/quick/pytest-of-quick/pytest-3551/test_main_refuses_run_apply_wi0/report.json'])
E    +    where <function main at 0xec00d6bc2980> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.main
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_main_refuses_run_apply_without_hold_before_reading_the_stacks
============================== 1 failed in 2.05s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_main_refuses_run_apply_without_hold_before_reading_the_stacks
============================== 1 passed in 1.93s ===============================
```

```
============================== 1 passed in 3.16s ===============================
```

```
============================== 1 passed in 3.74s ===============================
```

## Reasons

- **Tests the item.** Main refuses run apply without hold before reading the stacks.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the command line still refuses `run --apply` without `--hold` before any read, but under the old runs_after_m3_2 reason, not run_apply_needs_hold), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
