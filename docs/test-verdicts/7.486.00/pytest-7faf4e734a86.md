---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_runs_summary_expires_with_its_detail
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_runs_summary_expires_with_its_detail
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if (str(copy.get('pk')), str(copy.get('sk'))) in expired_with_summary:` became `if False:  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3293,7 +3293,7 @@
     waiting = 0
     for copy in items:
         family = gone_family(table, copy)
-        if (str(copy.get('pk')), str(copy.get('sk'))) in expired_with_summary:
+        if False:  # voc-eval3 break
             continue
         if family not in GONE_APPLIED or store.source_exists(table, copy[copier.MIGRATED_FROM]):
             continue
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____________ test_an_import_runs_summary_expires_with_its_detail ______________
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:365: in test_an_import_runs_summary_expires_with_its_detail
    assert (report['status'], report['expired']) == ('ready', {'import_runs': 2})
E   AssertionError: assert ('ready', {'import_runs': 3}) == ('ready', {'import_runs': 2})
E     
E     At index 1 diff: {'import_runs': 3} != {'import_runs': 2}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_runs_summary_expires_with_its_detail
======================== 1 failed, 64 passed in 19.88s =========================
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

============================== 1 passed in 1.08s ===============================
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

============================== 1 passed in 0.96s ===============================
```

## Reasons

The summary is how default's hard delete and export find the detail: both go, the detail first. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
