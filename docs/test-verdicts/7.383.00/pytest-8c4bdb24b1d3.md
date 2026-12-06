---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_writes_nothing_into_a_default_opened_before_the_lock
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_writes_nothing_into_a_default_opened_before_the_lock
```

## Break

In `scripts/workspaces/migrate_copy.py`, `if not m1.is_migrations_default(store.meta(ws)):` made `if not m1.is_migrations_default(store.meta(ws)) and False:`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index f97c391da..67234dbd1 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -444,7 +444,7 @@ def _own_default_ready(store: Store, report: Reporter, dry_run: Callable[[], Map
 def _still_migrating(store: Store, ws: str) -> None:
     """Under the lock, before a step's first write: default's ``META`` read again, NotFoundError when it is no longer
     the migration's ``migrating`` workspace (opened or deleted since the opening checks), so nothing is written."""
-    if not m1.is_migrations_default(store.meta(ws)):
+    if not m1.is_migrations_default(store.meta(ws)) and False:
         raise NotFoundError(DEFAULT_NOT_MIGRATING)
 
 
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
____ test_design_tools_writes_nothing_into_a_default_opened_before_the_lock ____
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:135: in test_design_tools_writes_nothing_into_a_default_opened_before_the_lock
    assert (report['status'], report['reason'], world.writes) == ('refused', 'default_not_migrating', [])
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_design_tools_writes_nothing_into_a_default_opened_before_the_lock
========================= 4 failed, 15 passed in 0.38s =========================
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

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

What it asserts: test design tools writes nothing into a default opened before the lock. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `if not m1.is_migrations_default(store.meta(ws)):` made `if not m1.is_migrations_default(store.meta(ws)) and False:`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
