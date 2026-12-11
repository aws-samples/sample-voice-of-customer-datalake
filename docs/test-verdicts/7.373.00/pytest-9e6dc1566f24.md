---
item: 7.373.00
test: voc-datalake/lambda/shared/test/test_migration_freeze.py::test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
digest: a16f3d5997af8f78ad01dce601a893efd46f790bb55d0020a7f54449403fac51
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze.py F               [100%]
voc-datalake/lambda/shared/test/test_migration_freeze.py:73: in test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
E   assert "MIGRATION_FREEZE_READ_ATTRIBUTES = ['pk', 'sk', 'status'] as const;" in '/**\n * What a domain API Lambda needs to act in a workspace (lambda/shared/request_workspace.py, docs/multi-workspac...y?.grant(role, ...KEY_ACTIONS_FOR_WRITE_ONLY_GRANT);\n  return { WORKSPACES_TABLE: workspacesTable.tableName };\n}\n\n'
FAILED voc-datalake/lambda/shared/test/test_migration_freeze.py::test_the_key_is_a_control_plane_row_never_a_workspaces_and_lockstep_with_the_grant
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze.py .               [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze.py .               [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze.py .               [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
