---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
digest: 99555fc12cf92aa4cef49b487653cb40a64384822e6fb1e0d9e04931ab033cc8
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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

(Refitted to the code as it is now, the same rule: the object step's delta refusal is gone (7.522.00); the break's two changes go in at the same places: a default no longer the migration's taken, and no page's META read.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return _own_default_ready(store, report, dry_run)` became `found, _ours = own_default(store)  # voc-eval3 break: a default no longer the migration's taken; return found if found is not None else _own_default_ready(store, report, dry_run)`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 3d66a151f..16f010c7e 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2974,7 +2974,8 @@ def import_processed_step(store: Store, dry_run: Callable[[], Mapping[str, Any]]
 def _object_step(plan: ObjectPlan, store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool,
                  holder: str, now: Callable[[], datetime], max_pages: int) -> dict[str, Any]:
     report = Reporter(plan.step, apply, now)
-    found = _own_default_ready(store, report, dry_run)
+    found, _ours = own_default(store)  # voc-eval3 break: a default no longer the migration's taken
+    found = found if found is not None else _own_default_ready(store, report, dry_run)
     if not isinstance(found, str):
         return found
     bucket = plan.bucket(store)
@@ -3149,8 +3150,7 @@ def _copy_objects_page(store: Store, plan: ObjectPlan, bucket: str, ws: str, hol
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
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,595+0000","service":"test-shared","workspace_id":"ws_01M9JFJY2FNQQVFM3HTNJBHKH8"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_import_processed_refuses_once_default_is_no_longer_the_migrations
============================== 1 failed in 0.85s ===============================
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

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.78s ===============================
```

## Reasons

Each copy into the import bucket fires the ingestor, which imports for an active workspace: M2 never runs on one (the step's opening check), so no copy of a processed file is imported again. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
