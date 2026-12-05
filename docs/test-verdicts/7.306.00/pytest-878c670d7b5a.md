---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_an_erasure_is_judged_by_its_last_progress_before_its_creation
digest: 757776a22e83c42e9e20d012e31c9e5d8370f4e3f4de65021c215c30dfc29d24
verdict: ACCEPT
evaluator: voc-eval/226
author: voc-mp-d/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-2 of the migration into default: the dry run's families placed by every form the code writes (a sweep holds the forms to the writers), the deployment's quiet judged by every kind of work read from its own table and re-read before quiet is judged (each reading bounded by its cap, never quiet on an old zero), the schedules and state machines named as the stacks name them, the raw and import buckets' prefixes counted by their kinds, and the report a new file its operator alone can read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_an_erasure_is_judged_by_its_last_progress_before_its_creation
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_quiet.py` line 243, one condition changed: `if key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live whi` becomes `if not key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -240,7 +240,7 @@
     if 'workspace_id' in item:
         return False
     key = str(item.get('sk', ''))
-    if key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live while under the hour
+    if not key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live while under the hour
         moved = last_moved(item)
         return moved is None or now - moved < ERASURE_LOCK_STALE
     if key.startswith('SRCLOCK#') and 'released_at' not in item:  # put_free_lock: held up to the hour itself
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:371: in test_an_erasure_is_judged_by_its_last_progress_before_its_creation
E   AssertionError: assert False is True
E    +  where False = <function erasure_row_live at 0xff2a7af2ef00>({'sk': 'er_1', 'status': 'running', 'created_at': '2026-12-04T09:00:00+00:00', 'progress_at': '2026-12-04T11:55:00+00:00'}, datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function erasure_row_live at 0xff2a7af2ef00> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.erasure_row_live
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_an_erasure_is_judged_by_its_last_progress_before_its_creation
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erasure is judged by its last progress before its creation.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_quiet.py` line 243, one condition changed: `if key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live whi` becomes `if not key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
