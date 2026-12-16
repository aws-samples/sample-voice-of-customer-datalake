---
item: 7.540.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_whose_end_cannot_be_read_reads_nothing
digest: b319d572b5b83a4af0ae49b458d95bc6cfc230eb99b740361b60526f1006a19b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the hold's follow-ups (the review of 7.533.00 and 7.534.00 at their carry), and one line for M3-2's route split.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_whose_end_cannot_be_read_reads_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

The alarm's check only refuses an event with no end at all, so an end that is no time still reads the freeze row.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/migration_hold.py b/voc-datalake/lambda/jobs/retention/migration_hold.py
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -174,7 +174,7 @@
     ``nothing_to_do`` (an event naming no hold, no voc-workspaces, the row gone or another's, a hold recorded again
     since, or the end still ahead). A failed read is counted (``HOLD_UNREAD``), then raises."""
     holder, until = event.get('freeze_holder'), event.get('hold_until')
-    if workspaces is None or not isinstance(holder, str) or migration_freeze.aware_time(until) is None:
+    if workspaces is None or not isinstance(holder, str) or until is None:  # voc-eval break
         # 7.540.00: no hold named, or an end that cannot be read (none, or no time): nothing to read
         return {'status': 'nothing_to_do'}
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py F   [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py:124: in test_an_event_whose_end_cannot_be_read_reads_nothing
E   AssertionError: Expected 'get_item' to not have been called. Called 1 times.
E   Calls: [call(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk, holder, held_at, hold_until'),
E    call().get('Item'),
E    call().get().__bool__(),
E    call().get().get('holder'),
E    call().get().get().__bool__(),
E    call().get().get().__str__()].
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py::test_an_event_whose_end_cannot_be_read_reads_nothing
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `migration_hold.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold_check.py .   [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** An event whose end cannot be read reads nothing.
- **Real path.** The real hold code (lambda/shared/migration_freeze.py, lambda/jobs/retention/migration_hold.py and scripts/workspaces/migrate_cutover.py) against moto's tables or its own store fakes, as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the alarm's check only refuses an event with no end at all, so an end that is no time still reads the freeze row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.540.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.540.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.540.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
