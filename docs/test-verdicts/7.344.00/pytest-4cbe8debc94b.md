---
item: 7.344.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_each_page_holds_the_lock_and_lets_it_go_so_an_erasure_takes_it_between_two
digest: a4032b2fb91348cf2234a47cdd5ca29251acd113e80facf376dabc04beda107b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_each_page_holds_the_lock_and_lets_it_go_so_an_erasure_takes_it_between_two
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migrate_copy.py` line 634, one condition changed: `_copy_one_page, store, step, ws, key, families, cursor, pages + 1, now), lock)` becomes `_copy_one_page, store, step, ws, key, families, cursor, pages, now), lock)`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -631,7 +631,7 @@
         stopped_at = partial(_refused_stop, report, lock, workspace_id=ws, families=_shown(families), pages=pages)
         try:
             after = _held_for_a_page(store, holder, partial(
-                _copy_one_page, store, step, ws, key, families, cursor, pages + 1, now), lock)
+                _copy_one_page, store, step, ws, key, families, cursor, pages, now), lock)
         except PageLockHeld as yielded:  # an erasure waits or holds the lock: a rerun resumes from the checkpoint
             return stopped_at(reason=yielded.reason)
         except CheckpointMoved:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py F              [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:323: in test_each_page_holds_the_lock_and_lets_it_go_so_an_erasure_takes_it_between_two
E   AssertionError: assert None == 'copied'
E    +  where None = <built-in method get of dict object at 0xe75fb69eb000>('outcome')
E    +    where <built-in method get of dict object at 0xe75fb69eb000> = {'status': 'refused', 'step': 'runs', 'applied': True, 'checked_at': '2026-12-05T12:00:00.587621+00:00', ...}.get
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_each_page_holds_the_lock_and_lets_it_go_so_an_erasure_takes_it_between_two
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each page holds the lock and lets it go so an erasure takes it between two.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 634, one condition changed: `_copy_one_page, store, step, ws, key, families, cursor, pages + 1, now), lock)` becomes `_copy_one_page, store, step, ws, key, families, cursor, pages, now), lock)`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.344.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
