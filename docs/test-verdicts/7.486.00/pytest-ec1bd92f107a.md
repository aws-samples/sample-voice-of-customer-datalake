---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
digest: 38875d57749f1e727cb7d6c4948e60008b3e90d9d74a30eb81d4f45cab51053d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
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

The test file run on this break; its section, red at its own assertion:

```
_ test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both __
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:378: in test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
    assert (report['status'], report['expired'], report['waiting']) == ('ready', {}, {'import_runs': 1})
E   AssertionError: assert ('ready', {},...ort_runs': 2}) == ('ready', {},...ort_runs': 1})
E     
E     At index 2 diff: {'import_runs': 2} != {'import_runs': 1}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both
======================== 2 failed, 63 passed in 17.77s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 1.03s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.96s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 1.12s ===============================
```

## Reasons

The ttl sweep took the summary's source, not the detail's yet: the summary is never removed before its detail (an orphan the hard delete and the export could not find), counted ``waiting``; its own ttl removes it later. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
