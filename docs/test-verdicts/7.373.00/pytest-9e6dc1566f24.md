---
item: 7.373.00
test: voc-datalake/lambda/shared/test/test_migration_freeze.py::test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
digest: f9e1f5537c0f323f64e558383aa4d7afe205ac801cdc30836b83f82812d254b1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_freeze.py::test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The read asks for an attribute the grant does not name.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -46,7 +46,7 @@
 FREEZE_PARTITION: Final = 'MIGRATION#freeze'
 FREEZE_KEY: Final = {'pk': FREEZE_PARTITION, 'sk': 'freeze'}
 #: What a reader reads of the row: its keys alone (its presence is the freeze).
-FREEZE_READ_ATTRIBUTES: Final = ('pk', 'sk')
+FREEZE_READ_ATTRIBUTES: Final = ('pk', 'sk', 'status')
 #: The freeze row's hold (7.533.00): its end and its start, written by M3's ``run --hold`` (its one home: the script
 #: takes both names from here).
 HOLD_UNTIL: Final = 'hold_until'
```

## Red

```
_ test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant _
<scratch>/voc-datalake/lambda/shared/test/test_migration_freeze.py:73: in test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
    assert f'MIGRATION_FREEZE_READ_ATTRIBUTES = [{names}] as const;' in grants
E   assert "MIGRATION_FREEZE_READ_ATTRIBUTES = ['pk', 'sk', 'status'] as const;" in '/**\n * What a domain API Lambda needs to act in a workspace (lambda/shared/request_workspace.py, docs/multi-workspac...y?.grant(role, ...KEY_ACTIONS_FOR_WRITE_ONLY_GRANT);\n  return { WORKSPACES_TABLE: workspacesTable.tableName };\n}\n\n'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_freeze.py::test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_freeze.py::test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **Tests the item.** The key is a control plane row never a workspaces and lockstep with the grant.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the read asks for an attribute the grant does not name), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.373.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
