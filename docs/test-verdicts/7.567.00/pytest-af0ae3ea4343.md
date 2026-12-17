---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_wired_release_check_reads_the_functions_and_the_checkout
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_wired_release_check_reads_the_functions_and_the_checkout
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

Store_for's release check reads only the first resource of the stacks, so a function on an older release goes unseen.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1222,7 +1222,7 @@
                                                                            {OPENING_BEGUN_AT: at}),
         schedule_hold=alarm.schedule, delete_hold_schedule=alarm.delete,
         schedule_freeze_check=check.schedule, delete_freeze_check=check.delete,
-        release_differs=lambda: release_differs(aws.client('lambda'), deployment.resources,
+        release_differs=lambda: release_differs(aws.client('lambda'), deployment.resources[:1],  # voc-eval break
                                                 checkout=m1.checkout_commit, version=m1.checkout_version),
         projects_switch=lambda: switch.switch_off(switch.function_switches(aws.client('lambda'),
                                                                            deployment.resources)),
```

## Red

```
______ test_the_wired_release_check_reads_the_functions_and_the_checkout _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:242: in test_the_wired_release_check_reads_the_functions_and_the_checkout
    assert store.release_differs() == "the checkout (7.586.0) and the release differ: ['7.585.0'] deployed"
E   assert None == "the checkout (7.586.0) and the release differ: ['7.585.0'] deployed"
E    +  where None = <function store_for.<locals>.<lambda> at 0xe838fba92560>()
E    +    where <function store_for.<locals>.<lambda> at 0xe838fba92560> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xe838fba91a60>, meta=<function store_for.<locals>.<lamb....<locals>.<lambda> at 0xe838fba926c0>, projects_ttl=<function projects_ttl_reader.<locals>.<lambda> at 0xe838fba92770>).release_differs
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_wired_release_check_reads_the_functions_and_the_checkout
============================== 1 failed in 1.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_wired_release_check_reads_the_functions_and_the_checkout
============================== 1 passed in 2.26s ===============================
```

```
============================== 1 passed in 2.19s ===============================
```

```
============================== 1 passed in 2.41s ===============================
```

## Reasons

- **Tests the item.** The wired release check reads the functions and the checkout.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (store_for's release check reads only the first resource of the stacks, so a function on an older release goes unseen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
