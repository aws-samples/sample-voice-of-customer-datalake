---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_reached_copy_goes_as_a_workspaces_item_counted_and_noted_for_defaults_lineage
digest: 44a5bc0aa29b01241a0083fed61c5caf06d8e8de7f784cea1f92863d6d7f1f87
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_reached_copy_goes_as_a_workspaces_item_counted_and_noted_for_defaults_lineage
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A deleted default copy is counted as a workspace's item but default is never noted for its lineage pass.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -157,8 +157,6 @@
             run['deleted_items'] += 1
             if scope is not None:
                 run[WORKSPACE_ITEM_COUNTER] = int(run.get(WORKSPACE_ITEM_COUNTER) or 0) + 1
-                # Its workspace's projects may cite it: the `workspace_lineage` phase looks its tombstone up there.
-                note_lineage_workspace(run, scope.ws)
         run['deleted_objects'] += objects
         # A workspace item's source too: the deployment's lineage pass looks up `{feedback_id}` tombstone keys, which
         # a workspace tombstone (`{ws}#{feedback_id}`) never is; the workspace's pass looks up its own.
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:89: in test_a_reached_copy_goes_as_a_workspaces_item_counted_and_noted_for_defaults_lineage
E   AssertionError: assert [] == ['ws_01M95KKA...BFYWD1G9DSDH']
E     
E     Right contains one more item: 'ws_01M95KKATNS8MKBFYWD1G9DSDH'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_reached_copy_goes_as_a_workspaces_item_counted_and_noted_for_defaults_lineage
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A reached copy goes as a workspaces item counted and noted for defaults lineage.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a deleted default copy is counted as a workspace's item but default is never noted for its lineage pass), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
