---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migration_lock.py::test_another_holders_take_keeps_the_mark_so_a_step_sees_it_before_its_next_page
digest: ed25d6b432cbab3e72f53ebbe1cda6fb0a945a77cc44358f16dcfa7b3dedb826
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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
@@ -72,7 +72,7 @@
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
E    +  where None = <function wanted at 0xfa0bc4547740>(dynamodb.Table(name='voc-aggregates'), datetime.datetime(2026, 12, 5, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function wanted at 0xfa0bc4547740> = lock.wanted
FAILED voc-datalake/lambda/shared/test/test_migration_lock.py::test_another_holders_take_keeps_the_mark_so_a_step_sees_it_before_its_next_page
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Another holders take keeps the mark so a step sees it before its next page.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a take removes the row's mark whoever made it (as a whole-row put would)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
