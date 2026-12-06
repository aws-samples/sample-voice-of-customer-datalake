---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]
digest: ef8479fc5389d41b24b3923934144a67340c429496364f1bad88c5d606c8d459
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of a person's own objectives and of the participants (#5 and #6 of the M2 split), with the listing-row hook the stores' indexes need.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]'
```

## Break

The objectives copy no longer refuses a `USERCTX#` partition with no sub: `objectives_item`'s refusal condition made `… and False` in `scripts/workspaces/migrate_copy.py`, so the row would be copied with a listing that has no sort key. In my scratch tree at train 8's frozen sha (884cb3681, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 83ff28128..31c9e0fc7 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -535,7 +535,7 @@ def participants_item(item: dict[str, Any]) -> dict[str, Any]:
 def objectives_item(item: dict[str, Any]) -> dict[str, Any]:
     """A person's objectives as they are, but a ``USERCTX#`` with no sub (no listing key) refuses
     (``unlisted_partition``)."""
-    if not str(item[copier.MIGRATED_FROM]['pk']).removeprefix('USERCTX#'):
+    if not str(item[copier.MIGRATED_FROM]['pk']).removeprefix('USERCTX#') and False:
         raise copier.ItemRefused('user_contexts', UNLISTED_PARTITION)
     return item
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False] _
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:139: in test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unlisted_partition',
E   AssertionError: assert ('ready', None, None) == ('refused', '...ser_contexts')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-06 12:00:00,541+0000","service":"test-shared","workspace_id":"ws_01M95KKB0SF5776FZF6FE6N846"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]
============================== 1 failed in 0.65s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.57s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

The gap I named in train 4 (7.346.00: objectives' no-sub refusal untested), filled by voc-mp-c's 7.365.01. A `USERCTX#` / `config` row names no person, so its listing would have no sort key. The copy's dry run (`apply` False) must refuse the step as `unlisted_partition` of `user_contexts` and write nothing outside the migration's own records. It runs through the real migrate_copy script over moto's tables, and its expected status, reason, family and rows are the test's own. Red at its first assertion on this break: the step is not refused. The `[True]` case is not the one registered: on this break it crashes in the product before its assertion (DynamoDB's empty key on the apply's write, my 18:22 pre-judge), so `register --replace` put `[False]` in its place.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
