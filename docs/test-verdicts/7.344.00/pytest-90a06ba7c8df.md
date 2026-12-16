---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_the_wired_store_yields_only_to_an_erasure_refused_the_lock
digest: 8ede7c7213cb1fdb7d17ae812d9802847a60bd93ff24946a4c65ce490653a75f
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

The migration's last two follow-ups: the lock held per page, and the checkpoint's design text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_the_wired_store_yields_only_to_an_erasure_refused_the_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_lock.py` line 129, one condition changed: `if not isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):` becomes `if isinstance(wanted_by, str) or not wanted_by or wanted_by == row.get(_HOLDER):`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_lock.py b/voc-datalake/lambda/shared/migration_lock.py
--- a/voc-datalake/lambda/shared/migration_lock.py
+++ b/voc-datalake/lambda/shared/migration_lock.py
@@ -129,7 +129,7 @@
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
_______ test_the_wired_store_yields_only_to_an_erasure_refused_the_lock ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:385: in test_the_wired_store_yields_only_to_an_erasure_refused_the_lock
    assert store.erasure_waiting() is True
E   assert False is True
E    +  where False = <function store_for.<locals>.<lambda> at 0xf60729242350>()
E    +    where <function store_for.<locals>.<lambda> at 0xf60729242350> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xf60729240f60>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xf60728aac250>, object_records=<function store_for.<locals>.<lambda> at 0xf60728aac300>).erasure_waiting
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_the_wired_store_yields_only_to_an_erasure_refused_the_lock
============================== 1 failed in 1.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_the_wired_store_yields_only_to_an_erasure_refused_the_lock
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **Tests the item.** The wired store yields only to an erasure refused the lock.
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
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.344.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
