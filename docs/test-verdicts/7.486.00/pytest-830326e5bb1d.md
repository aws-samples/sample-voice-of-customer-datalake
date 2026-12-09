---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept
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

The test file run on this break; its section, red at its own assertion:

```
_ test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept _
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:446: in test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
E   AssertionError: assert ('ready', None, None) == ('refused', '...'import_runs')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept
======================== 5 failed, 60 passed in 19.06s =========================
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

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.87s ===============================
```

## Reasons

The detail expired through its summary only while it is the migration's copy read: one changed in between (the read answering marks the copy no longer holds) fails the delete's condition and stops the family. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
