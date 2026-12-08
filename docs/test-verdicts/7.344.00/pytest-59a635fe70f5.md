---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_mark_older_than_wanted_for_is_not_yielded_to
digest: d7767c0e6da608774ddc349c9c2136eef53eb2ed6df8fb13cb237aad1ab003de
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_mark_older_than_wanted_for_is_not_yielded_to
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_lock.py` line 129, one condition changed: `if not isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):` becomes `if isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -128,7 +128,7 @@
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
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py F              [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:396: in test_a_mark_older_than_wanted_for_is_not_yielded_to
E   AssertionError: assert False is True
E    +  where False = <function erasure_waiting at 0xff4d39224d50>(dynamodb.Table(name='voc-aggregates'), (datetime.datetime(2026, 12, 8, 12, 0, 0, 909897, tzinfo=datetime.timezone.utc) + datetime.timedelta(seconds=120)))
E    +    where <function erasure_waiting at 0xff4d39224d50> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>.erasure_waiting
E    +    and   dynamodb.Table(name='voc-aggregates') = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xff4d35879220>, meta=<function store_fo...8A6GPM', workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}).aggregates
E    +    and   datetime.timedelta(seconds=120) = migration_lock.WANTED_FOR
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_mark_older_than_wanted_for_is_not_yielded_to
========================= 1 failed, 1 warning in 1.05s =========================
```

## Green

After `migration_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 2.16s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A mark older than wanted for is not yielded to.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_lock.py` line 129, one condition changed: `if not isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):` becomes `if isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.344.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
