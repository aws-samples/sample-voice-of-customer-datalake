---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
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
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py:110: in test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
E   AssertionError: assert None == 'doc_1'
E    +  where None = <built-in method get of dict object at 0xfb6832b42680>('document_id')
E    +    where <built-in method get of dict object at 0xfb6832b42680> = (None or {}).get
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
========================= 1 failed, 1 warning in 0.72s =========================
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
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_forms.py .             [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Defaults code finds the copied pin form its pins and test responses.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 634, one condition changed: `_copy_one_page, store, step, ws, key, families, cursor, pages + 1, now), lock)` becomes `_copy_one_page, store, step, ws, key, families, cursor, pages, now), lock)`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
