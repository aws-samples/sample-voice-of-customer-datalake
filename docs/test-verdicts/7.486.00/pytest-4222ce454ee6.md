---
item: 7.486.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttl_that_is_no_epoch_is_never_taken_for_passed[not-a-number]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttl_that_is_no_epoch_is_never_taken_for_passed[not-a-number]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return False` became `return True  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3278,7 +3278,7 @@
     try:
         return int(item['ttl']) <= datetime.fromisoformat(at).timestamp()
     except (KeyError, TypeError, ValueError):  # no ttl, or one that is no epoch: never taken for passed
-        return False
+        return True  # voc-eval3 break
 
 
 def gone_apply_page(store: Store, ws: str, table: str, items: Iterable[Mapping[str, Any]], counts: dict[str, int],
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_a_ttl_that_is_no_epoch_is_never_taken_for_passed[not-a-number] ______
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:536: in test_a_ttl_that_is_no_epoch_is_never_taken_for_passed
    assert script._ttl_passed(item, '2026-12-08T00:00:00+00:00') is False
E   AssertionError: assert True is False
E    +  where True = <function _ttl_passed at 0xf4d6c09cb110>({'ttl': 'soon'}, '2026-12-08T00:00:00+00:00')
E    +    where <function _ttl_passed at 0xf4d6c09cb110> = <module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>._ttl_passed

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_ttl_that_is_no_epoch_is_never_taken_for_passed[not-a-number]
======================== 3 failed, 62 passed in 18.05s =========================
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

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

`test_a_ttl_that_is_no_epoch_is_never_taken_for_passed`: as its name says. This case: `not-a-number`. Real path: M3's delta-gone step (scripts/workspaces/migrate_copy.py) over moto's tables through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
