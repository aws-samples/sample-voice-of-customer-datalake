---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
digest: f55762a4d086b1df3cc21fb481cbfd4665951b969107d0ebc14002acb55b883c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h/author
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's two S3 prefixes with no step: migrate_copy.py memory-imports copies the raw data bucket's import pages and import-processed the import bucket's archived files into default, so M1 no longer re…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
```

## Break

(Refitted to the code as it is now, the same rule: 7.503.00 added a per-page read of default's META to every prefix walk, a second wall: the step's opening check and that read both taken off.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return _own_default_ready(store, report, dry_run)` became `found, _ours = own_default(store)  # voc-eval3 break: a default no longer the migration's taken; return found if found is not None else _own_default_ready(store, report, dry_run)`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8444b0e83..65dda8791 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2803,7 +2803,8 @@ def _object_step(plan: ObjectPlan, store: Store, dry_run: Callable[[], Mapping[s
     report = Reporter(plan.step, apply, now)
     if store.delta and plan.step in NO_DELTA_PREFIX_STEPS:  # refused before any read, never a walk reported done
         return report(m1.REFUSED, reason=DELTA_NOT_BUILT)
-    found = _own_default_ready(store, report, dry_run)
+    found, _ours = own_default(store)  # voc-eval3 break: a default no longer the migration's taken
+    found = found if found is not None else _own_default_ready(store, report, dry_run)
     if not isinstance(found, str):
         return found
     bucket = plan.bucket(store)
@@ -2978,8 +2979,7 @@ def _copy_objects_page(store: Store, plan: ObjectPlan, bucket: str, ws: str, hol
     copied object by object (up to ``PAGE_BYTES``; the S3 import originals left behind and counted), the hold renewed
     before each write (PageLockHeld when it was lost), then its digest records and the checkpoint written; the next
     cursor (None at the walk's end) and the left-behind counts the checkpoint now holds."""
-    names = tuple(plan.prefixes)
-    _still_migrating(store, ws)  # opened or deleted since the last page: nothing more written
+    names = tuple(plan.prefixes)  # voc-eval3 break: and no page's META read
     walked = copier.walk_step(plan.step, store.delta)  # M2's step, or M3's delta pass of it
     standing = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, plan.store_name, walked)), names)
     if (standing.pages, standing.cursor, standing.done) != (page - 1, dict(cursor) if cursor else None, False):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_import_processed_refuses_once_default_is_no_longer_the_migrations ____
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:300: in test_import_processed_refuses_once_default_is_no_longer_the_migrations
    assert report['status'] == 'refused'
E   AssertionError: assert 'ready' == 'refused'
E     
E     - refused
E     + ready
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,596+0000","service":"test-shared","workspace_id":"ws_01M9DASG2G20EVS4QVP3E1165H"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
============================== 1 failed in 0.88s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 1.21s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

Each copy into the import bucket fires the ingestor, which imports for an active workspace: M2 never runs on one (the step's opening check), so no copy of a processed file is imported again. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
