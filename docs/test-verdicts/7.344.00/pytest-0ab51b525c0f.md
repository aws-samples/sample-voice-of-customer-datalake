---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migration_lock.py::test_a_refused_taker_marks_the_row_as_wanted_and_the_next_take_clears_it
digest: 821d91a0145ca40e0daafef2a34ad995f858a3531d35d4550d976c677bf55467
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

The migration's last two follow-ups: the lock held per page, and the checkpoint's design text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_lock.py::test_a_refused_taker_marks_the_row_as_wanted_and_the_next_take_clears_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_lock.py` line 89, `!=` made `==`: `if (before.get('Attributes') or {}).get(_WANTED_BY) == holder_id:` becomes `if (before.get('Attributes') or {}).get(_WANTED_BY) != holder_id:`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -87,7 +87,7 @@
                 _mark_wanted(table, holder_id, now)
             raise MigrationLockHeld from error
         raise
-    if (before.get('Attributes') or {}).get(_WANTED_BY) == holder_id:
+    if (before.get('Attributes') or {}).get(_WANTED_BY) != holder_id:
         _clear_own_mark(table, holder_id)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_lock.py:165: in test_a_refused_taker_marks_the_row_as_wanted_and_the_next_take_clears_it
E   AssertionError: assert {'pk': 'MIGRA...0+00:00', ...} == {'pk': 'MIGRA...:00:00+00:00'}
E     
E     Omitting 4 identical items, use -vv to show
E     Left contains 2 more items:
E     {'wanted_at': '2026-12-05T12:00:00+00:00', 'wanted_by': 'erasure-run-1'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_lock.py::test_a_refused_taker_marks_the_row_as_wanted_and_the_next_take_clears_it
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A refused taker marks the row as wanted and the next take clears it.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 89, `!=` made `==`: `if (before.get('Attributes') or {}).get(_WANTED_BY) == holder_id:` becomes `if (before.get('Attributes') or {}).get(_WANTED_BY) != holder_id:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.344.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
