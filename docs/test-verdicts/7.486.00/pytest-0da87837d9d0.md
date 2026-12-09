---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttld_and_a_no_ttl_import_run_gone_in_one_freeze_stop_and_keep_both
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttld_and_a_no_ttl_import_run_gone_in_one_freeze_stop_and_keep_both
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `counted = f'{family}{NO_TTL}' if family in EXPIRES_BY_TTL and not copy.get('ttl') else family` became `counted = family  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3088,7 +3088,7 @@
             continue
         read += 1
         if not store.source_exists(table, copy[copier.MIGRATED_FROM]):
-            counted = f'{family}{NO_TTL}' if family in EXPIRES_BY_TTL and not copy.get('ttl') else family
+            counted = family  # voc-eval3 break
             gone[counted] = gone.get(counted, 0) + 1
     return read
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_a_ttld_and_a_no_ttl_import_run_gone_in_one_freeze_stop_and_keep_both ___
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:339: in test_a_ttld_and_a_no_ttl_import_run_gone_in_one_freeze_stop_and_keep_both
    assert (report['status'], report.get('reason'), report.get('gone')) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...s#no_ttl': 1})
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttld_and_a_no_ttl_import_run_gone_in_one_freeze_stop_and_keep_both
======================== 2 failed, 63 passed in 17.91s =========================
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

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.80s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.78s ===============================
```

## Reasons

Both gone in the same freeze: the walk's verdict comes before any apply, so M3 stops on the one with no ttl, the ttl'd one kept too, nothing expired (the refusal has no ``expired`` count at all). Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
