---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `waiting += 1  # counted with the page's end, so a redone page never counts it twice` became `waiting += 1; counts['import_runs#detail_waiting'] = counts.get('import_runs#detail_waiting', 0) + 1  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3300,7 +3300,7 @@
         held()
         detail = _with_detail_first(store, ws, table, copy, run[2]) if family == 'import_runs' else True
         if detail is False:
-            waiting += 1  # counted with the page's end, so a redone page never counts it twice
+            waiting += 1; counts['import_runs#detail_waiting'] = counts.get('import_runs#detail_waiting', 0) + 1  # voc-eval3 break
             continue
         if isinstance(detail, tuple):  # expired with its summary: counted once, never again on this page
             expired_with_summary.add(detail)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both __
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:378: in test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
    assert (report['status'], report['expired'], report['waiting']) == ('ready', {}, {'import_runs': 1})
E   AssertionError: assert ('ready', {},...ort_runs': 2}) == ('ready', {},...ort_runs': 1})
E     
E     At index 2 diff: {'import_runs': 2} != {'import_runs': 1}
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,716+0000","service":"test-shared","workspace_id":"ws_01M9DASG68KR67VFNGGQYZ6Y4Z"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
============================== 1 failed in 1.05s ===============================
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

============================== 1 passed in 0.94s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.94s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.95s ===============================
```

## Reasons

The ttl sweep took the summary's source, not the detail's yet: the summary is never removed before its detail (an orphan the hard delete and the export could not find), counted ``waiting``; its own ttl removes it later. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
