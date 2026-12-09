---
item: 7.501.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
digest: f55762a4d086b1df3cc21fb481cbfd4665951b969107d0ebc14002acb55b883c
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

3h-M3: M3's delta for the `memory-imports` step; import-processed still refused there, its reason written.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `NO_DELTA_PREFIX_STEPS: Final = frozenset({PROCESSED_PLAN.step})` became `NO_DELTA_PREFIX_STEPS: Final = frozenset({MEMORY_IMPORTS_PLAN.step, PROCESSED_PLAN.step})  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2755,7 +2755,7 @@
 #: the ingestor skips such keys or the cut-over waits for their events (voc-lead's call), the delta copies none.
 #: ``memory-imports`` runs: its copies fire no trigger (the raw bucket's ``ws/`` rules are the product documents'
 #: extensions), and a page is written once and never rewritten or deleted.
-NO_DELTA_PREFIX_STEPS: Final = frozenset({PROCESSED_PLAN.step})
+NO_DELTA_PREFIX_STEPS: Final = frozenset({MEMORY_IMPORTS_PLAN.step, PROCESSED_PLAN.step})  # voc-eval3 break
 
 
 def objects_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations _
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:347: in test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
    assert (report['status'], report.get('reason')) == ('refused', 'default_taken')  # the opening check's own
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ('refused', 'delta_not_built') == ('refused', 'default_taken')
E     
E     At index 1 diff: 'delta_not_built' != 'default_taken'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
========================= 3 failed, 23 passed in 3.95s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.68s ===============================
```

## Reasons

`test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations`: as its name says. Real path: M2's and M3's prefix steps (scripts/workspaces/migrate_copy.py, memory-imports and import-processed) over moto's buckets; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
