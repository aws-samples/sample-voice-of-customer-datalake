---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_runs_record_keeps_the_refusals_code_never_their_details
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_runs_record_keeps_the_refusals_code_never_their_details
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

The run's record keeps a refusal's details (switch_off) too.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -223,7 +223,7 @@
                      'verify_step',
                      'marked_at', 'freeze_kept', 'opening_reason', 'opening_stopped_at', 'opening_freeze_state',
                      'opening_step_reason', 'opening_step_part', 'opening_held', HOLD_UNTIL, 'opening_begun',
-                     'hold_alarm_left', 'freeze_check_left', 'ttl_warning', 'ttl_status')
+                     'hold_alarm_left', 'freeze_check_left', 'ttl_warning', 'ttl_status', 'switch_off')  # voc-eval break
 
 
 @dataclass(frozen=True)
```

## Red

```
_______ test_the_runs_record_keeps_the_refusals_code_never_their_details _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:87: in test_the_runs_record_keeps_the_refusals_code_never_their_details
    assert not {'release_detail', 'switch_off'} & set(script.RUN_FIELDS)
E   AssertionError: assert not ({'release_detail', 'switch_off'} & {'changed', 'delta_reason', 'delta_status', 'delta_step', 'delta_steps', 'error_code', ...})
E    +  where {'changed', 'delta_reason', 'delta_status', 'delta_step', 'delta_steps', 'error_code', ...} = set(('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', ...))
E    +    where ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', ...) = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.RUN_FIELDS
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_runs_record_keeps_the_refusals_code_never_their_details
============================== 1 failed in 2.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_runs_record_keeps_the_refusals_code_never_their_details
============================== 1 passed in 1.97s ===============================
```

```
============================== 1 passed in 1.95s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

- **Tests the item.** The runs record keeps the refusals code never their details.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the applied run's record keeps the switch_off list of function names next to the reason code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
