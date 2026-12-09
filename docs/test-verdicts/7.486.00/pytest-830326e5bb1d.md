---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept
digest: bc7171d5cc18a16a341c3507f133880283872a8afd4dd3cb9e4313633a76fa75
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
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

3h-M3, slice M3-3b, part 3b-3a: M3's delta expires import_runs' copies whose source expired on its ttl, a run's summary only with its detail.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `detail = run_detail_of(copy[copier.MIGRATED_FROM])` became `detail = None  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3256,7 +3256,7 @@
     ``at`` (the sweep's lag: the run's two rows share their ttl, so a passed one is the same expiry; the migration's copy
     read; one changed since stops the family). The expired detail copy's key, or True, when the summary may go; False
     when its detail is still live in the deployment (``DETAIL_WAITING``). Any other copy: True."""
-    detail = run_detail_of(copy[copier.MIGRATED_FROM])
+    detail = None  # voc-eval3 break
     if detail is None:
         return True
     key = {**detail, 'pk': copier.default_prefix(ws) + detail['pk']}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:446: in test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
E   AssertionError: assert ('ready', None, None) == ('refused', '...'import_runs')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,798+0000","service":"test-shared","workspace_id":"ws_01M9DASG8TJEFAKPQ3RS4TPGCC"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept
============================== 1 failed in 1.15s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.89s ===============================
```

## Reasons

The detail expired through its summary only while it is the migration's copy read: one changed in between (the read answering marks the copy no longer holds) fails the delete's condition and stops the family. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
