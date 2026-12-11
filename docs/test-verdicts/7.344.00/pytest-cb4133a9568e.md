---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migration_lock.py::test_the_mark_is_read_strongly_consistent_and_a_failed_read_raises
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_lock.py::test_the_mark_is_read_strongly_consistent_and_a_failed_read_raises
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

The lock's mark is read eventually consistent.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -122,7 +122,7 @@
 def wanted(table: Any, now: datetime) -> str | None:
     """Who was refused the lock within ``WANTED_FOR`` and has not taken it since (the row's mark, unless it names the
     row's own holder: that taker has it), or None: one strongly consistent GetItem. A failed read raises."""
-    row = consistent_item(table, MIGRATION_LOCK_KEY, ('pk', _WANTED_BY, _WANTED_AT, _HOLDER))
+    row = table.get_item(Key=dict(MIGRATION_LOCK_KEY), ConsistentRead=False).get('Item')
     if row is None:
         return None
     wanted_at, wanted_by = row.get(_WANTED_AT), row.get(_WANTED_BY)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_lock.py:242: in test_the_mark_is_read_strongly_consistent_and_a_failed_read_raises
E   assert False is True
FAILED voc-datalake/lambda/shared/test/test_migration_lock.py::test_the_mark_is_read_strongly_consistent_and_a_failed_read_raises
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_lock.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The mark is read strongly consistent and a failed read raises.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the lock's mark is read eventually consistent), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.344.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
