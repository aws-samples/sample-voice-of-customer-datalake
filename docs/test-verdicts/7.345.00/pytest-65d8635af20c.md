---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_a_different_form_at_defaults_key_stops_the_step_and_keeps_it
digest: 938547593b351f7c2f92fd299f622ae765a80736aacf90e0b26fce0d72a40c49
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

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_a_different_form_at_defaults_key_stops_the_step_and_keeps_it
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
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py:135: in test_a_different_form_at_defaults_key_stops_the_step_and_keeps_it
E   AssertionError: assert ('refused', '..._moved', None) == ('refused', '...edback_forms')
E     
E     At index 1 diff: 'checkpoint_moved' != 'family_differs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_a_different_form_at_defaults_key_stops_the_step_and_keeps_it
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py .             [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py .             [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py .             [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A different form at defaults key stops the step and keeps it.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 634, one condition changed: `_copy_one_page, store, step, ws, key, families, cursor, pages + 1, now), lock)` becomes `_copy_one_page, store, step, ws, key, families, cursor, pages, now), lock)`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
