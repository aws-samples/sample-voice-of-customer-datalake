---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_releases_the_lock_it_took
digest: 7df2baa2c0b15aa5465f6aae5669e72d89cc4e11cdf5229a102973dee1aac313
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the plugins and design-tools steps held at their edges (the review notes of 7.366.00 and 7.367.00): neither writes into a default that was opened or deleted after its opening checks, an AWS fa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_releases_the_lock_it_took
```

## Break

In `scripts/workspaces/migrate_copy.py`, `if not _release(store, holder):` made `if not (True or _release(store, holder)):`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index f97c391da..6155852f6 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -347,7 +347,7 @@ def _held_for_a_page(store: Store, holder: str, work: Callable[[], Any], state:
     try:
         return work()
     finally:
-        if not _release(store, holder):
+        if not (True or _release(store, holder)):
             state.released = False
 
 
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
_________________ test_design_tools_releases_the_lock_it_took __________________
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:116: in test_design_tools_releases_the_lock_it_took
    assert (world.taken, world.released) == ([HOLDER], [HOLDER])
E   AssertionError: assert (['migration-m2-grd123'], []) == (['migration-...n-m2-grd123'])
E     
E     At index 1 diff: [] != ['migration-m2-grd123']
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_releases_the_lock_it_took
========================= 4 failed, 15 passed in 0.39s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

What it asserts: test design tools releases the lock it took. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `if not _release(store, holder):` made `if not (True or _release(store, holder)):`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
