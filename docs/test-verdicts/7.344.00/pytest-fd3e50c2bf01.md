---
item: 7.344.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_an_erasure_waits_while_the_migration_holds_the_lock_and_deletes_nothing
digest: e7698523c81907cf14e3ac5b4ebd75126a9dc36356b23bb0bf0839308baad751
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_an_erasure_waits_while_the_migration_holds_the_lock_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_lock.py` line 129, one condition changed: `if not isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):` becomes `if isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -126,7 +126,7 @@
     wanted_at, wanted_by = row.get(_WANTED_AT), row.get(_WANTED_BY)
     if not isinstance(wanted_at, str) or wanted_at < (now - WANTED_FOR).isoformat():
         return None
-    if not isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):
+    if isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):
         return None
     return wanted_by
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py F         [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py:190: in test_an_erasure_waits_while_the_migration_holds_the_lock_and_deletes_nothing
E   AssertionError: assert None == 'erasure-b51549f2adb6'
E    +  where None = <function wanted at 0xf20dffd72610>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 5, 12, 0, 0, 305188, tzinfo=datetime.timezone.utc))
E    +    where <function wanted at 0xf20dffd72610> = migration_lock.wanted
E    +    and   datetime.datetime(2026, 12, 5, 12, 0, 0, 305188, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xb3605b642cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xb3605b642cb8> = datetime.now
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_hold.py::test_an_erasure_waits_while_the_migration_holds_the_lock_and_deletes_nothing
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_hold.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure waits while the migration holds the lock and deletes nothing.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 129, one condition changed: `if not isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):` becomes `if isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
