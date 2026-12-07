---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_an_erasure_is_judged_by_its_last_progress_before_its_creation
digest: 619d902eb07aa4329eeecfd8ee55c2427c3a0291f254d551727e0d9e9724f7fd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_an_erasure_is_judged_by_its_last_progress_before_its_creation ______
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:371: in test_an_erasure_is_judged_by_its_last_progress_before_its_creation
    assert quiet.erasure_row_live(item, NOW) is True
E   AssertionError: assert False is True
E    +  where False = <function erasure_row_live at 0xf7bf63e8d640>({'sk': 'er_1', 'status': 'running', 'created_at': '2026-12-04T09:00:00+00:00', 'progress_at': '2026-12-04T11:55:00+00:00'}, datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function erasure_row_live at 0xf7bf63e8d640> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.erasure_row_live
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_an_erasure_is_judged_by_its_last_progress_before_its_creation
============================== 1 failed in 0.37s ===============================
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

voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** An erasure is judged by its last progress before its creation.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_quiet.py` line 243, one condition changed: `if key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live whi` becomes `if not key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
