---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migration_lock.py::test_another_holders_take_keeps_the_mark_so_a_step_sees_it_before_its_next_page
digest: 04b50628abe83e68c0da9ae8a25bbe3a9cf0eec0156bfe73eebfd46b11ddb2be
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's last two follow-ups: the lock held per page, and the checkpoint's design text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_lock.py::test_another_holders_take_keeps_the_mark_so_a_step_sees_it_before_its_next_page
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A take removes the row's mark whoever made it (as a whole-row put would).

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -74,7 +74,7 @@
         raise ValueError('a migration lock holder is named')
     try:
         before = table.update_item(
-            Key=dict(MIGRATION_LOCK_KEY), UpdateExpression='SET #holder = :me, #locked = :now REMOVE #released',
+            Key=dict(MIGRATION_LOCK_KEY), UpdateExpression='SET #holder = :me, #locked = :now REMOVE #released, wanted_by',
             # A row with no locked_at names no live holder (``holder`` reads it free): free here too.
             ConditionExpression=('attribute_not_exists(pk) OR attribute_exists(#released) OR attribute_not_exists(#locked) '
                                  'OR #locked < :stale OR #holder = :me'),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_lock.py:175: in test_another_holders_take_keeps_the_mark_so_a_step_sees_it_before_its_next_page
E   AssertionError: assert None == 'erasure-run-1'
E    +  where None = <function wanted at 0xef53d1c3f7f0>(dynamodb.Table(name='voc-aggregates'), datetime.datetime(2026, 12, 5, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function wanted at 0xef53d1c3f7f0> = lock.wanted
FAILED voc-datalake/lambda/shared/test/test_migration_lock.py::test_another_holders_take_keeps_the_mark_so_a_step_sees_it_before_its_next_page
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** Another holders take keeps the mark so a step sees it before its next page.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a take removes the row's mark whoever made it (as a whole-row put would)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.344.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
