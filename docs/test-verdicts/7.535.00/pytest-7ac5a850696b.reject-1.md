---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_support_erased_between_m2_and_m3_counts_once_in_default
digest: d63f74e7bcd7556f79eb6267a3d7afe96514531125465a6004cf4e461e0af064
verdict: REJECT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_support_erased_between_m2_and_m3_counts_once_in_default
```

## Break

In `voc-datalake/lambda/jobs/retention/boards_rekey.py`, `return {MIGRATED_FROM: {'pk': source['pk'], 'sk': support_key(request_id, support_id)['sk']}}` became `return {MIGRATED_FROM: dict(source)}  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards_rekey.py b/voc-datalake/lambda/jobs/retention/boards_rekey.py
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -67,7 +67,7 @@
     source = row.get(MIGRATED_FROM)
     if not isinstance(source, Mapping) or 'pk' not in source:
         return {}
-    return {MIGRATED_FROM: {'pk': source['pk'], 'sk': support_key(request_id, support_id)['sk']}}
+    return {MIGRATED_FROM: dict(source)}  # voc-eval3 break
 
 
 def request_id_of(row: Mapping[str, Any]) -> str:
```

## Red

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
________ test_a_support_erased_between_m2_and_m3_counts_once_in_default ________
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:580: in test_a_support_erased_between_m2_and_m3_counts_once_in_default
    delta = copied(_delta(script, deployment))
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/shared/test/migrate_scripts.py:189: in copied
    _held((report['status'], report.get('outcome')) == ('ready', 'copied'), report)
voc-datalake/lambda/shared/test/migrate_scripts.py:196: in _held
    raise AssertionError(what)
E   AssertionError: {'status': 'refused', 'step': 'feature-boards', 'applied': True, 'checked_at': '2026-12-11T12:00:00.920310+00:00', 'dry_run': {'status': 'ready', 'refused': []}, 'workspace_id': 'ws_01M9JFJY1XVJ80XJ7KCE3N6EN1', 'families': {'feedback_boards': {'read': 0, 'copied': 0, 'already': 0, 'changed': 0, 'recopied': 0}}, 'pages': 0, 'reason': 'family_differs', 'family': 'feedback_boards', 'operator': 'arn:aws:iam::111122223333:role/Operator', 'run_recorded': True}
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,577+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1XVJ80XJ7KCE3N6EN1"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_support_erased_between_m2_and_m3_counts_once_in_default
============================== 1 failed in 1.03s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 1.04s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 1.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 1.00s ===============================
```

## Reasons

M2 copies sam's +1; one erasure job then re-keys the deployment's +1 and default's copy to ONE key (the job's and the request's, ``erased_support_id``), default's keeping its copy markers with ``migrated_from.sk`` the new key. M3's delta finds the deployment's re-keyed +1 at that key, the migration's own copy (the engine's ``_ours``), and puts it again over it (``recopied``), never as a new row: default keeps exactly one +1 for sam, and its totals stay what they were before the delta. Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`AssertionError: {'status': 'refused', 'step': 'feature-boards', 'applied': True, 'checked_at': '2026-12-11T12:00:00.920310+00:00', 'dry_run': {'status': 'ready'`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). Every break of the rule (the erasure's re-key rewrites default's copied +1's migrated_from to the deployment's new key, boards_rekey.py _copy_marker) leaves sam's row in default at the shared key with a migrated_from other than the one the copy of the deployment's re-keyed +1 carries, and migration_copy.py _ours takes a row for the migration's own only on an exact match of migrated_from (with migrated_at beside it), so M3's delta meets it as another writer's and refuses (family_differs) inside the shared helper migrate_scripts.py copied, before the test's own asserts (recopied, one +1 for sam, the totals); a wrong pk, a wrong sk, the old marker kept or no marker all refuse the same way, and only the correct marker lets the step be ready.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** Read the delta's status in the test's own file: `delta = _delta(script, deployment)` then `assert (delta['status'], delta.get('outcome'), delta.get('reason')) == ('ready', 'copied', None), delta` in place of `delta = copied(_delta(script, deployment))`.
